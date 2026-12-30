"""Keep a form from being entered twice.

Two layers, because neither is enough alone: a ledger of what this program entered, which knows
nothing about what a person typed, and a comparison with the units read from UltraTax.
Nothing here decides that a form may be skipped or removed. It stops, and a person decides: two W-2s
from one employer, or two accounts at one broker, are not duplicates.

The ledger holds keyed hashes only: no name, EIN, account number or amount.
"""
import hashlib
import hmac
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from spike import ein as ein_check
from spike.ein import REVIEW, STOP, Finding

CONSOLIDATED = "1099-CONSOLIDATED"
# A consolidated statement holds these, so the same payer must not come in both ways (Broker and B&D).
CONSOLIDATED_PARTS = frozenset({"1099-INT", "1099-DIV", "1099-B", "1099-OID", "1099-MISC"})


class LedgerError(Exception):
    """The ledger cannot be trusted: stop and have a person look."""


class NotCleared(Exception):
    """The form may not be entered yet. `findings` says why."""

    def __init__(self, findings):
        super().__init__("; ".join(f.message for f in findings))
        self.findings = findings


@dataclass(frozen=True)
class Form:
    client: str
    year: int
    form: str           # "W-2", "1099-R", CONSOLIDATED ...
    ein: str
    recipient: str      # T, S or J
    amounts: dict = field(hash=False)  # box -> amount
    account: str = ""   # account or control number
    corrected: bool = False
    name: str = ""      # payer, for comparing with units that show no EIN

    def __post_init__(self):
        if not self.client.strip():
            raise ValueError("a form needs a client")
        if ein_check.normalize(self.ein) is None:
            raise ValueError("a form needs a complete EIN: run ein.check_source first")
        if self.recipient not in ("T", "S", "J"):
            raise ValueError("recipient must be T, S or J")
        if not clean_amounts(self.amounts):
            raise ValueError("a form needs at least one amount, or duplicates cannot be told apart")


def clean_amounts(amounts: dict) -> dict:
    """Box -> cents. Zero and empty boxes are dropped: 0.00 and blank are the same form."""
    cleaned = {}
    for box, amount in amounts.items():
        if amount is None or str(amount).strip() == "":
            continue
        text = re.sub(r"[$,\s]", "", str(amount))
        text = f"-{text[1:-1]}" if text.startswith("(") and text.endswith(")") else text
        try:
            cents = int((Decimal(text) * 100).to_integral_exact())
        except (InvalidOperation, ValueError, OverflowError):
            raise ValueError(f"box {box}: not an amount") from None
        if cents:
            cleaned[str(box).strip().lower()] = cents
    return cleaned


def _account(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def _form_name(text: str) -> str:
    return text.strip().upper()


def _overlap(a: str, b: str) -> bool:
    return (a == CONSOLIDATED and b in CONSOLIDATED_PARTS) or (b == CONSOLIDATED and a in CONSOLIDATED_PARTS)


class Ledger:
    """An append-only file of what was entered. One program at a time: UltraTax has one cursor."""

    def __init__(self, path, key: str):
        if len(key or "") < 16:
            raise LedgerError("the ledger key is missing or shorter than 16 characters")
        self._path, self._key = Path(path), key.encode("utf-8")
        self._read()  # a wrong key or a damaged file shows up now, not in the middle of a form

    def _hash(self, *parts) -> str:
        return hmac.new(self._key, json.dumps(parts).encode("utf-8"), hashlib.sha256).hexdigest()

    def _describe(self, form: Form) -> dict:
        client = form.client.strip().upper()
        scope = [client, int(form.year), ein_check.normalize(form.ein)]
        account = _account(form.account)
        return {
            "payer": self._hash("payer", *scope),
            "form": _form_name(form.form),
            "recipient": form.recipient,
            "account": self._hash("account", *scope, account) if account else "",
            "amounts": self._hash("amounts", *scope, sorted(clean_amounts(form.amounts).items())),
        }

    def _read(self) -> dict:
        """Entries by id, each with its latest status."""
        if not self._path.exists():
            return {}
        entries = {}
        lines = self._path.read_text(encoding="utf-8").splitlines()
        try:
            if not hmac.compare_digest(json.loads(lines[0])["key_check"], self._hash("key check")):
                raise LedgerError("the ledger was written with another key")
            for line in lines[1:]:
                row = json.loads(line)
                if row["status"] == "started":
                    entries[row["id"]] = row
                else:
                    entries[row["id"]]["status"] = row["status"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LedgerError(f"the ledger is damaged ({type(error).__name__}): a person must look") from error
        return entries

    def _append(self, row: dict) -> None:
        """Written through to the disk before returning, so a crash cannot lose it."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        rows = [] if self._path.exists() else [{"key_check": self._hash("key check")}]
        with self._path.open("a", encoding="utf-8", newline="\n") as file:
            for item in rows + [row]:
                file.write(json.dumps(item) + "\n")
            file.flush()
            os.fsync(file.fileno())

    def check(self, form: Form) -> list:
        """Findings against everything entered before."""
        new, findings = self._describe(form), []
        for old in self._read().values():
            if old["status"] == "abandoned" or old["payer"] != new["payer"]:
                continue
            if old["form"] != new["form"]:
                if _overlap(old["form"], new["form"]):
                    findings.append(Finding(STOP, "two-screens",
                                            f"{old['form']} of this payer was entered: it may already hold this {new['form']}"))
                continue
            if old["status"] == "started":
                findings.append(Finding(STOP, "unfinished",
                                        f"entry {old['id']} of this payer was started and never finished: "
                                        "look in UltraTax, then finish or abandon it"))
                continue
            same_amounts = old["amounts"] == new["amounts"]
            same_person = old["recipient"] == new["recipient"]
            other_account = old["account"] and new["account"] and old["account"] != new["account"]
            if form.corrected:
                findings.append(Finding(REVIEW, "corrected",
                                        "a corrected form replaces the one entered before; do not add it as another unit"))
            elif same_amounts and same_person and not other_account:
                findings.append(Finding(STOP, "duplicate", f"the same form was entered on {old['at'][:10]}"))
            elif same_amounts:
                findings.append(Finding(REVIEW, "same-amounts",
                                        "same payer and same amounts, but another "
                                        + ("person" if not same_person else "account")))
            elif same_person:
                findings.append(Finding(REVIEW, "same-payer",
                                        "a form of this payer was entered with other amounts: a second form, or a correction?"))
        return findings

    def begin(self, form: Form, units, approved_by: str = "") -> str:
        """Record that typing is about to start, and return the entry id. Call before the first key.

        `units`: what UltraTax already holds, see check_units. Raises NotCleared when there is any
        finding, unless a person approved it. An unfinished entry cannot be approved away.
        """
        findings = self.check(form) + check_units(form, units)
        unfinished = any(f.code == "unfinished" for f in findings)
        if findings and (unfinished or not approved_by.strip()):
            raise NotCleared(findings)
        entry = dict(self._describe(form), id=uuid.uuid4().hex[:12], status="started", at=_now())
        if findings:
            entry.update(approved_by=approved_by.strip(), approved=sorted({f.code for f in findings}))
        self._append(entry)
        return entry["id"]

    def finish(self, entry_id: str) -> None:
        """The form is in UltraTax and was read back correctly."""
        self._close(entry_id, "done")

    def abandon(self, entry_id: str) -> None:
        """A person made sure that nothing of this form is left in UltraTax."""
        self._close(entry_id, "abandoned")

    def open_entry(self, form: Form) -> str:
        """The id of the started, unfinished entry of exactly this form."""
        new = self._describe(form)
        same = ("payer", "form", "recipient", "account", "amounts")
        found = [e["id"] for e in self._read().values()
                 if e["status"] == "started" and all(e[key] == new[key] for key in same)]
        if len(found) != 1:
            raise LedgerError(f"{len(found)} open entries of this form, expected one")
        return found[0]

    def _close(self, entry_id: str, status: str) -> None:
        entry = self._read().get(entry_id)
        if entry is None or entry["status"] != "started":
            raise LedgerError(f"entry {entry_id} is not open")
        self._append({"id": entry_id, "status": status, "at": _now()})


def check_units(form: Form, units) -> list:
    """Findings against the units UltraTax already holds for this kind of form, whoever typed them.

    `units` is a list of {"ein": ..., "name": ..., "amounts": {...}, "recipient": ...}; any may be missing.
    Without an EIN, as in the interest statement, the names are compared. A unit of the same payer without
    amounts is one to fill in, not a reason to add another. An EIN may be masked down to its last four
    digits. None means UltraTax could not be read, which is
    not the same as an empty list.
    """
    if units is None:
        return [Finding(REVIEW, "not-read", "the units in UltraTax were not read, so only the ledger was checked")]
    ein, findings = ein_check.normalize(form.ein), []
    for number, unit in enumerate(units, 1):
        text = (unit.get("ein") or "").strip()
        full = ein_check.normalize(text)
        last_four = re.search(r"\d{4}$", text)
        names = ein_check.company_key(form.name), ein_check.company_key(unit.get("name"))
        if full is None and last_four is None:
            if not all(names):
                findings.append(Finding(REVIEW, "unit-not-comparable",
                                        f"unit {number} in UltraTax shows neither an EIN nor a name to compare"))
                continue
            if names[0] != names[1]:
                if ein_check.similar_company(*names):
                    findings.append(Finding(REVIEW, "similar-name",
                                            f"unit {number} in UltraTax has a similar payer name: the same company?"))
                continue
        elif (full or last_four[0]) != (ein if full else ein[-4:]):
            continue
        amounts = clean_amounts(unit.get("amounts") or {})
        if not amounts and "amounts" in unit:
            findings.append(Finding(REVIEW, "empty-unit", f"unit {number} in UltraTax is this payer without amounts: "
                                    "fill it in instead of adding another"))
            continue
        held = clean_amounts(form.amounts)  # UltraTax shows whole dollars
        same = bool(amounts) and all(cents in (held.get(box, 0), (held.get(box, 0) + 50) // 100 * 100)
                                     for box, cents in amounts.items())
        if (full or last_four is None) and same and unit.get("recipient", form.recipient) == form.recipient:
            findings.append(Finding(STOP, "in-ultratax", f"unit {number} in UltraTax already holds this form"))
        else:
            findings.append(Finding(REVIEW, "maybe-in-ultratax", f"unit {number} in UltraTax may be from the same payer"))
    return findings


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")
