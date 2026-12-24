"""Checks on the cleaning step and on the extracted curriculum. No API key or database needed."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from extract import extract_json_from_text, normalize_code, normalize_credits, normalize_rows  # noqa: E402


def load():
    return json.loads((ROOT / "demo" / "data.json").read_text(encoding="utf-8"))


def test_cleaning():
    assert normalize_code(" csc 3309 ") == "CSC3309"
    assert normalize_credits("3 SCH") == 3
    assert normalize_credits(None) == 0
    assert extract_json_from_text('Here:\n```json\n{"a": 1}\n```') == {"a": 1}


def test_hand_fixes_are_applied():
    rows = normalize_rows("math", [{"Course Code": "EGR 2302", "Prerequisites": "wrong"}])
    assert rows.loc[0, "Prerequisites"] == "MTH1303"


def test_no_course_requires_itself_through_a_chain():
    needs = {}
    for edge in load()["edges"]:
        needs.setdefault(edge["course"], set()).add(edge["requires"])

    done = set()

    def visit(code, path):
        assert code not in path, f"prerequisite cycle: {' -> '.join([*path, code])}"
        if code not in done:
            for other in needs.get(code, ()):
                visit(other, [*path, code])
            done.add(code)

    for code in needs:
        visit(code, [])


def test_demo_data_matches_the_sheets():
    before = load()
    path = ROOT / "demo" / "data.json"
    saved = path.read_bytes()
    try:
        subprocess.run([sys.executable, str(ROOT / "demo" / "build_data.py")], check=True, capture_output=True)
        assert load() == before, "demo/data.json is out of date: run python demo/build_data.py"
    finally:
        path.write_bytes(saved)
