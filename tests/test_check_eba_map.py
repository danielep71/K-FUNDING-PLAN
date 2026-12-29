"""Tests for tools/check_eba_map.py.

The checks of the map start from the repository's own map and break one thing
at a time. The comparison with the official file reads a small workbook that
the test writes, because the repository holds no copy of that file.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_eba_map  # noqa: E402

Edit = Callable[[dict[str, Any]], object]


def template(data: dict[str, Any], code: str) -> dict[str, Any]:
    return next(t for t in data["templates"] if t["code"] == code)


def row(data: dict[str, Any], code: str, number: str) -> dict[str, Any]:
    return next(r for r in template(data, code)["rows"] if r["row"] == number)


def group(*items: str) -> dict[str, Any]:
    return {"description": "A group", "items": list(items)}


def current() -> dict[str, Any]:
    data = json.loads((ROOT / check_eba_map.MAP).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def problems_of(data: object, annex: bytes | None = None) -> list[str]:
    """The problems of a map in a throw-away repository."""
    with tempfile.TemporaryDirectory(prefix="eba-map-") as directory:
        root = Path(directory)
        (root / "docs/methodology").mkdir(parents=True)
        (root / check_eba_map.MAP).write_text(
            data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        guideline = data.get("guideline") if isinstance(data, dict) else None
        sha256 = guideline.get("sha256") if isinstance(guideline, dict) else ""
        (root / check_eba_map.SOURCES).write_text(f"| `SRC-05` | Annex II | `{sha256}` |\n",
                                                  encoding="utf-8")
        if annex is None:
            return check_eba_map.check(root).problems
        (root / "annex.xlsx").write_bytes(annex)
        return check_eba_map.check(root, root / "annex.xlsx").problems


def edited(*edits: Edit) -> list[str]:
    data = current()
    for edit in edits:
        edit(data)
    return problems_of(data)


def is_memo(data: dict[str, Any], name: str) -> bool:
    """Whether an item is one that its description calls a memo."""
    return str(data["items"][name]["description"]).startswith("Memo: ")


class MapTest(unittest.TestCase):
    def test_the_repository_map_passes(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(check_eba_map.main([]), 0)
        self.assertEqual(output.getvalue(), "eba-map: PASS (0 problem(s), 292 row(s))\n")

    def test_a_missing_repeated_or_unknown_code_fails(self) -> None:
        def swap_code(data: dict[str, Any]) -> None:
            row(data, "P02.06", "0105")["row"] = "015"
        cases: tuple[tuple[Edit, list[str]], ...] = (
            (lambda d: template(d, "P01.01")["rows"].pop(3), ["P01.01 row 035: missing"]),
            (lambda d: template(d, "P02.01")["rows"].append(row(d, "P02.01", "030")),
             ["P02.01 row 030: held 2 times"]),
            (swap_code, ["P02.06 row 0105: missing", "P02.06 row 015: not in the EBA templates"]),
            (lambda d: d["templates"].pop(3), ["template P02.01: missing"]),
            (lambda d: template(d, "P02.04")["columns"].update({"030": "year_2"}),
             ["P02.04 column 030: not in the EBA templates"]),
        )
        for edit, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual([p for p in edited(edit) if "no row uses" not in p], expected)

    def test_each_coverage_needs_its_fields(self) -> None:
        cases: tuple[tuple[str, str, dict[str, Any], str], ...] = (
            ("P01.01", "035", {"reason": None}, "needs one of the listed reasons"),
            ("P01.01", "035", {"reason": "because"}, "needs one of the listed reasons"),
            ("P01.01", "035", {"terms": {"cash": 1}}, "a row not covered has no items"),
            ("P01.01", "205", {"assumption": None}, "needs one of the listed assumptions"),
            ("P01.01", "205", {"terms": {"cash": 1}}, "a split row has two or more items"),
            ("P01.01", "030", {"assumption": "reserve-share"}, "only a split row"),
            ("P01.01", "030", {"reason": "country"}, "only a row not covered has a reason"),
            ("P01.01", "030", {"terms": None}, "needs its items in terms"),
            ("P01.01", "030", {"terms": {"gold": 1}}, "unknown item gold"),
            ("P01.01", "030", {"terms": {"household_loans": 2}}, "is not 1 or -1"),
            ("P01.01", "030", {"terms": {"lcr": 1}}, "which year_end does not aggregate"),
            ("P01.01", "030", {"coverage": "partial"}, "coverage is not one of"),
            ("P01.01", "030", {"unit": "EUR"}, "unit is not one of"),
            ("P01.01", "030", {"columns": ["020"]}, "columns are not among"),
            ("P01.01", "030", {"label": " "}, "label is not a text"),
            ("P01.01", "030", {"cell": "D10"}, "unknown keys ['cell']"),
            ("P01.03", "030", {"annual_rule": "year_sum"}, "which year_sum does not aggregate"),
            ("P01.02", "020", {"terms": {"equity": 1}}, "another row of the template also holds"),
            ("P01.02", "250", {"terms": {"cash": 1, "equity": 1}}, "exactly one item"),
        )
        for code, number, change, expected in cases:
            with self.subTest(expected=expected, change=change):
                data = current()
                target = row(data, code, number)
                target.update(change)
                for key in [key for key, value in target.items() if value is None]:
                    del target[key]
                found = problems_of(data)
                self.assertTrue(any(expected in problem for problem in found), found)

    def test_a_broken_structure_fails(self) -> None:
        cases: tuple[tuple[Edit, str], ...] = (
            (lambda d: d.pop("reasons"), "reasons"),
            (lambda d: d.update(kind="other"), "kind is not eba-map"),
            (lambda d: d["guideline"].pop("version"), "guideline: not an object"),
            (lambda d: d["items"]["cash"].update(kind="cell"), "item cash: needs"),
            (lambda d: d.update(items=[]), "items: not an object"),
            (lambda d: d["reasons"].update(country=""), "reasons: not an object"),
            (lambda d: d.update(templates={}), "templates: not a list"),
            (lambda d: d.update(aggregates=[]), "aggregates: not an object"),
            (lambda d: d["aggregates"].update(loans={}), "aggregate loans: needs a description"),
            (lambda d: d["aggregates"].update(cash=group("equity", "other_assets")),
             "aggregate cash: an item has the same name"),
            (lambda d: d["aggregates"].update(one=group("cash", "cash")),
             "aggregate one: needs two or more different items"),
            (lambda d: d["aggregates"].update(gold=group("cash", "gold")),
             "aggregate gold: unknown item gold"),
            (lambda d: d["aggregates"].update(mixed=group("cash", "lcr")),
             "aggregate mixed: its items are not of one kind"),
            (lambda d: d["templates"][0].pop("sign"), "P01.01: "),
            (lambda d: d["templates"][0].update(applies_to="nobody"), "applies_to is not"),
            (lambda d: d["templates"][0].update(columns=["010"]), "columns is not an object"),
            (lambda d: d["templates"][0].update(rows=["010"]), "rows is not a list"),
            (lambda d: d["items"].update(gold={"kind": "stock", "description": "Gold"}),
             "items: no row uses gold"),
            (lambda d: d["reasons"].update(other="Other."), "reasons: no row uses other"),
            (lambda d: d["guideline"].update(source="SRC-99"), "has no row of SRC-99"),
        )
        for edit, expected in cases:
            with self.subTest(expected=expected):
                found = edited(edit)
                self.assertTrue(any(expected in problem for problem in found), found)
        for text in ("{", "[]", '{"kind": 1, "kind": 2}'):
            with self.subTest(text=text):
                self.assertEqual(len(problems_of(text)), 1)

    def test_a_total_holds_every_item_of_its_details(self) -> None:
        """What a balance sheet total adds up is what the rows of its template hold."""
        data = current()
        for code, number in (("P01.01", "220"), ("P01.02", "390")):
            total = row(data, code, number)
            details = {name for r in template(data, code)["rows"] if r is not total
                       for name in r.get("terms", {}) if not is_memo(data, name)}
            with self.subTest(code=code):
                self.assertEqual(set(total["terms"]), details)

    def test_a_memo_item_enters_no_total_and_no_aggregate(self) -> None:
        """A memo item is a part of other items, or is off the balance sheet."""
        data = current()
        memo = {name for name in data["items"] if is_memo(data, name)}
        self.assertLessEqual({"guaranteed_deposits", "undrawn_credit_lines"}, memo)
        sums = {code + number: set(row(data, code, number)["terms"])
                for code, number in (("P01.01", "220"), ("P01.02", "340"), ("P01.02", "390"))}
        sums |= {name: set(group["items"]) for name, group in data["aggregates"].items()}
        for name, items in sums.items():
            with self.subTest(sum=name):
                self.assertFalse(items & memo)

    def test_each_instrument_of_the_templates_has_an_item_of_its_own(self) -> None:
        """The deposits, loans and debt securities that the templates tell apart stay apart."""
        data = current()
        for code, numbers in (
                ("P01.01", "030 100 180 190 195 197"),
                ("P01.02", "020 060 130 140 145 147 160 170 191 192 193 194 195 196 250 280 310"),
                ("P05.00", "0030 0050 0070 0090 0110 0130 0180 0210 0240"),
                ("P05.00", "0040 0060 0080 0100 0120 0140 0190 0220 0250"),
                ("P02.05", "120 130 140 150 160 170 190 200 210")):
            for number in numbers.split():
                with self.subTest(code=code, row=number):
                    self.assertEqual(row(data, code, number)["coverage"], "direct")

    def test_operating_income_adds_up_and_interest_stays_apart(self) -> None:
        """The interest rows share no item with the other income, and the total holds them all."""
        data = current()
        for code in ("P04.01", "P04.02"):
            income, expense, total = (row(data, code, n)["terms"] for n in ("010", "090", "355"))
            other = {name for number in ("200", "210", "354")
                     for name in row(data, code, number)["terms"]}
            with self.subTest(code=code):
                self.assertFalse(other & {*income, *expense})
                self.assertEqual(total, {**income, **{name: -1 for name in expense},
                                         **dict.fromkeys(other, 1)})

    def test_the_command_fails_on_a_problem(self) -> None:
        output = io.StringIO()
        with tempfile.TemporaryDirectory(prefix="eba-map-") as empty, \
                contextlib.redirect_stdout(output):
            self.assertEqual(check_eba_map.main(["--root", empty]), 1)
        self.assertIn("eba-map: FAIL (1 problem(s), 0 row(s))", output.getvalue())


def workbook(data: dict[str, Any]) -> bytes:
    """An .xlsx file with the map's templates, one per sheet, as the official file has them."""
    shared: list[str] = []

    def cell(column: str, number: int, text: str) -> str:
        shared.append(text)
        return f'<c r="{column}{number}" t="s"><v>{len(shared) - 1}</v></c>'

    space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package = "http://schemas.openxmlformats.org/package/2006/relationships"
    count = len(data["templates"])
    # The relationship ids run backwards, so only the workbook gives the order.
    sheets = "".join(f'<sheet name="S{n}" sheetId="{n}" r:id="rId{count - n}"/>'
                     for n in range(1, count + 1))
    targets = "".join(f'<Relationship Id="rId{count - n}" Type="{office}/worksheet" '
                      f'Target="worksheets/sheet{n}.xml"/>' for n in range(1, count + 1))
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("xl/workbook.xml", f'<workbook {space} xmlns:r="{office}">'
                         f"<sheets>{sheets}</sheets></workbook>")
        archive.writestr("xl/_rels/workbook.xml.rels",
                         f'<Relationships xmlns="{package}">{targets}</Relationships>')
        for position, entry in enumerate(data["templates"], start=1):
            lines = [cell("B", 1, f"P {entry['code'][1:]} - {entry['title']}"),
                     "".join(cell("DEFGH"[i], 2, code) for i, code in enumerate(entry["columns"]))]
            heading = None
            for item in entry["rows"]:
                if item.get("heading") != heading:
                    heading = item["heading"]
                    lines.append(cell("C", len(lines) + 1, heading))
                number = len(lines) + 1
                lines.append(cell("B", number, item["row"])
                             + cell("C", number, item["label"].replace(" ", "  \n", 1)))
            rows = "".join(f"<row>{line}</row>" for line in lines)
            archive.writestr(f"xl/worksheets/sheet{position}.xml",
                             f"<worksheet {space}><sheetData>{rows}</sheetData></worksheet>")
        archive.writestr("xl/sharedStrings.xml", f"<sst {space}>" + "".join(
            f"<si><t>{escape(text)}</t></si>" for text in shared) + "</sst>")
    return stream.getvalue()


class AnnexTest(unittest.TestCase):
    def compare(self, *edits: Edit) -> list[str]:
        """The problems of the current map against a file whose content was edited."""
        official = current()
        for edit in edits:
            edit(official)
        annex = workbook(official)
        data = current()
        data["guideline"]["sha256"] = hashlib.sha256(annex).hexdigest()
        return problems_of(data, annex)

    def test_the_same_content_passes(self) -> None:
        self.assertEqual(self.compare(), [])

    def test_the_sheets_are_read_in_workbook_order(self) -> None:
        """Excel does not pad the numbers of the sheet files: sheet10 is not before sheet2."""
        self.assertGreater(len(current()["templates"]), 9)
        with tempfile.TemporaryDirectory(prefix="eba-map-") as directory:
            path = Path(directory) / "annex.xlsx"
            path.write_bytes(workbook(current()))
            self.assertEqual(list(check_eba_map.annex_templates(path)),
                             [entry["code"] for entry in current()["templates"]])

    def test_a_different_file_or_content_fails(self) -> None:
        cases: tuple[tuple[Edit, str], ...] = (
            (lambda d: row(d, "P01.01", "010").update(label="Gold"), "P01.01 row 010 reads 'Gold'"),
            (lambda d: row(d, "P05.00", "0190").update(heading="Notes"), "under 'Notes'"),
            (lambda d: template(d, "P01.03")["rows"].pop(), "P01.03 has 9 rows, the map 10"),
            (lambda d: template(d, "P02.04")["columns"].update({"030": "year_2"}),
             "P02.04 has the columns 010 020 030"),
            (lambda d: d["templates"].pop(), "its templates are"),
        )
        for edit, expected in cases:
            with self.subTest(expected=expected):
                found = self.compare(edit)
                self.assertTrue(any(expected in problem for problem in found), found)
        self.assertIn("is not the one the map records", problems_of(current(), b"other")[0])
        data = current()
        data["guideline"]["sha256"] = hashlib.sha256(b"other").hexdigest()
        self.assertIn("annex: cannot be read", problems_of(data, b"other")[0])


if __name__ == "__main__":
    unittest.main()
