"""Every made-up form in samples/ is one its script accepts."""
import json
from pathlib import Path

import pytest

from spike import broker, forms, k1, payers, w2

LOADERS = {"W-2": w2.load, "1099-INT": payers.parts, "1099-DIV": payers.parts, "1099-G": payers.parts,
           "SSA-1099": forms.load, "1099-R": forms.load, "1099-CONSOLIDATED": broker.load, **dict.fromkeys(k1.KINDS, k1.load)}


@pytest.mark.parametrize("path", sorted(Path("samples").glob("*.json")), ids=lambda p: p.stem)
def test_the_sample_is_accepted(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("payer", "x"):
        pytest.skip("this one takes the payer from the row on the screen")
    LOADERS[data["form"]](data, "TEST01")
