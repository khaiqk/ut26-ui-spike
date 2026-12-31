"""Enter one form of the web portal, from its JSON file to the read-back in UltraTax, with the script made for it.

    python enter_portal.py check  FILE [--answers A]                                    convert only, UltraTax is not touched
    python enter_portal.py plan   FILE [--answers A] --client "..."                     and read the screen, typing nothing
    python enter_portal.py type   FILE [--answers A] --client "..." --approved-by XY    and type it, read it back
    python enter_portal.py resume FILE [--answers A] --client "..." --approved-by XY    go on after a stop

FILE is never changed. What only a person can say stands in A; what is still missing is listed and nothing is typed.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from portal import LOADERS
from spike import k1, portal
from spike.interest import Stop

SCRIPTS = {"W-2": "enter_w2.py", "1099-INT": "enter_1099.py", "1099-DIV": "enter_1099.py", "1099-G": "enter_1099.py",
           "1099-R": "enter_form.py", "SSA-1099": "enter_form.py", "1099-CONSOLIDATED": "enter_broker.py",
           **dict.fromkeys(k1.KINDS, "enter_k1.py")}


def prepare(file: Path, answers: Path = None, report=print) -> dict:
    """The data for the script. Raises Stop while the form is not complete, or holds what the script refuses."""
    said = json.loads(answers.read_text(encoding="utf-8")) if answers else None
    made = portal.convert(json.loads(file.read_text(encoding="utf-8")), said)
    for title, gaps in (("a person has to say", made.missing), ("no place", made.unplaced), ("not typed", made.left_out)):
        for gap in gaps:
            report(f"  {title}: {gap.box}: {gap.text}")
    if made.missing or made.unplaced:
        raise Stop("the form is not complete, nothing is typed")
    LOADERS[made.data["form"]](made.data, "check")
    return made.data


def main(argv=None, run=subprocess.call) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "plan", "type", "resume"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--answers", type=Path, help="JSON with what a person says about this form")
    parser.add_argument("--client", default="", help="exactly as in the brackets of the window title")
    parser.add_argument("--approved-by", default="", help="initials of the person who approved the open points")
    args = parser.parse_args(argv)
    try:
        data = prepare(args.file, args.answers)
    except (Stop, ValueError, KeyError) as reason:
        print(f"STOPPED: {reason}")
        return 2
    print(f"{args.file.name}: complete, for {SCRIPTS[data['form']]}")
    if args.command == "check":
        return 0
    out = Path("sessions/portal") / args.file.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    sys.stdout.flush()
    approved = ["--approved-by", args.approved_by] if args.approved_by else []
    return run([sys.executable, SCRIPTS[data["form"]], args.command, "--client", args.client, "--form", str(out), *approved])


if __name__ == "__main__":
    sys.exit(main())
