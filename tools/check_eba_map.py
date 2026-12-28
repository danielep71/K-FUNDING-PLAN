#!/usr/bin/env python3
"""Check the map from the EBA funding plan templates to the items of the model.

docs/methodology/eba-map.json gives each coded row of the templates its place
in the model: the item or items it corresponds to, or the reason why the model
does not cover it. docs/methodology/EBA_MAP.md explains the fields.

CODES holds the row and column codes of the templates, transcribed from the
official file apart from the map, so a row that is missing from the map, held
twice or not in the templates fails the check. The check also requires:

- a known coverage, unit, sign, annual rule and applicability;
- for a direct row, one item that no other single-item row of the template
  shares; for an aggregated row, at least one item; for a split row, two or
  more items and a named assumption; for a row not covered, a named reason;
- for each covered row, items of a kind that its annual rule can aggregate;
- no item, assumption or reason that no row uses;
- for each aggregate, a name of its own and two or more items of one kind;
- the guideline's source, with its SHA-256, in docs/methodology/SOURCES.md.

With --annex FILE the check also reads the official file, requires the SHA-256
that the map records, and compares every template, column code, row code, label
and heading, in order. The repository holds no copy of that file.

Usage: python tools/check_eba_map.py [--annex FILE] [--root .]
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import zipfile
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_data_contract  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAP = Path("docs/methodology/eba-map.json")
SOURCES = Path("docs/methodology/SOURCES.md")
# The column codes and the row codes of each template of EBA/GL/2019/05, Annex II.
CODES: dict[str, tuple[str, str]] = {
    "P01.01": ("010 030 040 050",
               "010 020 030 035 040 041 070 091 092 093 096 097 100 105 110 111 140 150 161 162 "
               "163 164 167 168 180 181 182 183 190 191 192 193 195 197 200 205 207 211 220 230 "
               "240"),
    "P01.02": ("010 030 040 050",
               "010 020 030 051 052 060 070 090 100 111 112 113 115 130 131 132 133 140 141 142 "
               "143 145 147 150 160 170 180 190 191 192 193 194 195 196 220 250 280 310 340 350 "
               "360 370 381 390 400"),
    "P01.03": ("010 030 040 050",
               "010 012 014 020 030 032 034 035 036 040"),
    "P02.01": ("010 030 040 050",
               "010 020 030"),
    "P02.02": ("010 030 040 050",
               "005 010 020 030 040"),
    "P02.03": ("010 030 040 050 060",
               "010 020 030 040"),
    "P02.04": ("010 020",
               "010 020 031 032 050 060 071 072 085 090 100 110 120 130 140 150 160 170"),
    "P02.05": ("010 020",
               "010 020 031 032 050 060 071 072 079 081 082 083 084 085 086 087 088 089 090 100 "
               "110 120 130 140 150 160 170 180 190 200 210"),
    "P02.06": ("010 030 040 050",
               "0105 032 035 037 038 0405 062 065 070 080 090"),
    "P02.07": ("010 030 040 050",
               "010 020 021 050 071 072 075 080 090 091 120 130 141 142 143 145 160 161 162 163 "
               "170 171 172 173 180 190"),
    "P02.08": ("010 030 040 050",
               "010 020 041 045 050 060 080 090 101 102 103 105 120 121 122 123 130 131 132 133 "
               "140 150"),
    "P04.01": ("010 020 030 040",
               "010 090 160 200 210 220 280 285 287 290 295 340 350 354 355 360 370 380 390 425 "
               "430 455 460 520 590 609 610 620 630 632 640 670"),
    "P04.02": ("010 020 030 040",
               "010 090 200 210 297 354 355 360 390 455 460 609 610 620 630 632 640 670"),
    "P05.00": ("010 020 030 040",
               "0010 0020 0030 0040 0050 0060 0070 0080 0090 0100 0110 0120 0130 0140 0150 0160 "
               "0170 0180 0190 0200 0210 0220 0230 0240 0250 0260"),
}
UNITS = {"amount": "Amount", "percent": "Per cent"}
SIGNS = {"positive": "Positive", "signed": "Can be negative"}
# The annual rules, with the kinds of item that each one can aggregate.
ANNUAL_RULES = {
    "year_end": ("Value at year end", frozenset({"stock"})),
    "year_sum": ("Sum of the months of the year", frozenset({"flow"})),
    "year_end_weighted": ("Average rate, weighted by the balances at year end",
                          frozenset({"rate"})),
    "recalculated": ("Recalculated from its components at year end", frozenset({"ratio"})),
}
APPLIES_TO = {
    "every": "Every institution",
    "small": "Small and non-complex institutions",
    "other": "Institutions that are not small and non-complex",
    "other_restructuring": "Institutions that are not small and non-complex and plan a "
                           "significant restructuring",
}
PERIODS = frozenset({"reference_date", "year_1", "year_2", "year_3", "comment"})
COVERAGES = {"direct": "Direct", "aggregated": "Aggregated", "split": "Split",
             "not_covered": "Not covered"}
KINDS = frozenset().union(*(kinds for _, kinds in ANNUAL_RULES.values()))
MAP_KEYS = frozenset({"schema_version", "kind", "guideline", "items", "aggregates",
                      "assumptions", "reasons", "templates"})
GUIDELINE_KEYS = frozenset({"title", "version", "file_date", "source", "sha256"})
TEMPLATE_KEYS = frozenset({"code", "title", "applies_to", "columns", "unit", "sign",
                           "annual_rule", "rows"})
ROW_KEYS = frozenset({"row", "label", "coverage"})
OPTIONAL_ROW_KEYS = frozenset({"heading", "terms", "assumption", "reason", "unit", "sign",
                               "annual_rule", "columns"})
CODE = re.compile(r"[0-9]{3,4}")
TEMPLATE_TITLE = re.compile(r"P ([0-9]{2}\.[0-9]{2})\b")
SHEET_XML = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEET_LINK = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


@dataclass
class EbaMap:
    """The parsed map, with the problems found while reading it."""

    data: dict[str, Any] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    @property
    def templates(self) -> list[dict[str, Any]]:
        return list(self.data.get("templates", []))


def setting(template: Mapping[str, Any], row: Mapping[str, Any], key: str) -> Any:
    """A row's unit, sign, annual rule or columns: its own value or its template's."""
    return row.get(key, template.get(key))


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def texts_problems(data: Mapping[str, Any], key: str) -> list[str]:
    values = data[key]
    if not isinstance(values, dict) or not all(is_text(value) for value in values.values()):
        return [f"{key}: not an object of non-empty texts"]
    return []


def aggregates_problems(aggregates: object, items: Mapping[str, Any]) -> list[str]:
    """The problems of the named groups of items."""
    if not isinstance(aggregates, dict):
        return ["aggregates: not an object"]
    problems = []
    for name, group in aggregates.items():
        if (not isinstance(group, dict) or group.keys() != {"description", "items"}
                or not is_text(group["description"]) or not isinstance(group["items"], list)):
            problems.append(f"aggregate {name}: needs a description and a list of items")
            continue
        members = [str(member) for member in group["items"]]
        unknown = [member for member in members if member not in items]
        if name in items:
            problems.append(f"aggregate {name}: an item has the same name")
        if len(members) < 2 or len(set(members)) != len(members):
            problems.append(f"aggregate {name}: needs two or more different items")
        if unknown:
            problems.append(f"aggregate {name}: unknown item {', '.join(unknown)}")
        elif len({items[member]["kind"] for member in members}) > 1:
            problems.append(f"aggregate {name}: its items are not of one kind")
    return problems


def top_problems(data: object) -> list[str]:
    """The problems of everything except the rows; empty when the rows can be read."""
    if not isinstance(data, dict):
        return ["not a JSON object"]
    problem = check_data_contract.keys_problem(data, MAP_KEYS)
    if problem is not None:
        return [problem]
    if data["schema_version"] != 1 or data["kind"] != "eba-map":
        return ["schema_version is not 1 or kind is not eba-map"]
    guideline = data["guideline"]
    if (not isinstance(guideline, dict) or guideline.keys() != GUIDELINE_KEYS
            or not all(is_text(value) for value in guideline.values())):
        return [f"guideline: not an object with the texts {', '.join(sorted(GUIDELINE_KEYS))}"]
    problems = texts_problems(data, "assumptions") + texts_problems(data, "reasons")
    items = data["items"]
    if not isinstance(items, dict):
        return [*problems, "items: not an object"]
    for name, item in items.items():
        if (not isinstance(item, dict) or item.keys() != {"kind", "description"}
                or item["kind"] not in KINDS or not is_text(item["description"])):
            problems.append(f"item {name}: needs a description and a kind among "
                            f"{', '.join(sorted(KINDS))}")
    if not problems:
        problems += aggregates_problems(data["aggregates"], items)
    templates = data["templates"]
    if not isinstance(templates, list) or not all(isinstance(t, dict) for t in templates):
        return [*problems, "templates: not a list of objects"]
    return problems


def codes_problems(where: str, found: Sequence[str], expected: Sequence[str]) -> list[str]:
    """Codes missing, held more than once, or not in the templates."""
    counts = Counter(found)
    return ([f"{where} {code}: missing" for code in expected if code not in counts]
            + [f"{where} {code}: held {count} times" for code, count in counts.items()
               if count > 1]
            + [f"{where} {code}: not in the EBA templates" for code in counts
               if code not in expected])


def settings_problems(where: str, values: Mapping[str, Any]) -> list[str]:
    allowed: dict[str, Mapping[str, object]] = {"unit": UNITS, "sign": SIGNS,
                                                "annual_rule": ANNUAL_RULES}
    return [f"{where}: {key} is not one of {', '.join(options)}"
            for key, options in allowed.items() if key in values
            and values[key] not in list(options)]


def terms_problems(where: str, row: Mapping[str, Any], rule: object,
                   items: Mapping[str, Any]) -> list[str]:
    """The problems of a covered row's items."""
    terms = row.get("terms")
    if not isinstance(terms, dict) or not terms:
        return [f"{where}: a covered row needs its items in terms"]
    problems = [f"{where}: the factor of {name} is not 1 or -1" for name, factor in terms.items()
                if type(factor) is not int or factor not in (1, -1)]
    problems += [f"{where}: unknown item {name}" for name in terms if name not in items]
    if problems or rule not in ANNUAL_RULES:
        return problems
    kinds = ANNUAL_RULES[str(rule)][1]
    return [f"{where}: {name} is a {items[name]['kind']}, which {rule} does not aggregate"
            for name in terms if items[name]["kind"] not in kinds]


def coverage_problems(where: str, row: Mapping[str, Any], data: Mapping[str, Any]) -> list[str]:
    """What each coverage requires and excludes."""
    coverage = row["coverage"]
    if coverage not in list(COVERAGES):
        return [f"{where}: coverage is not one of {', '.join(COVERAGES)}"]
    problems = []
    if coverage == "not_covered":
        if row.get("reason") not in list(data["reasons"]):
            problems.append(f"{where}: a row not covered needs one of the listed reasons")
        if "terms" in row:
            problems.append(f"{where}: a row not covered has no items")
    elif "reason" in row:
        problems.append(f"{where}: only a row not covered has a reason")
    if coverage == "split":
        if row.get("assumption") not in list(data["assumptions"]):
            problems.append(f"{where}: a split row needs one of the listed assumptions")
    elif "assumption" in row:
        problems.append(f"{where}: only a split row has an assumption")
    count = len(row["terms"]) if isinstance(row.get("terms"), dict) else 0
    if coverage == "direct" and count != 1:
        problems.append(f"{where}: a direct row has exactly one item")
    if coverage == "split" and count < 2:
        problems.append(f"{where}: a split row has two or more items")
    return problems


def row_problems(where: str, template: Mapping[str, Any], row: Mapping[str, Any],
                 data: Mapping[str, Any]) -> list[str]:
    missing = sorted(ROW_KEYS - row.keys())
    unknown = sorted(row.keys() - ROW_KEYS - OPTIONAL_ROW_KEYS)
    if missing or unknown:
        return [f"{where}: missing keys {missing}, unknown keys {unknown}"]
    problems = [f"{where}: {key} is not a text" for key in ("label", "heading")
                if key in row and not is_text(row[key])]
    problems += settings_problems(where, row) + coverage_problems(where, row, data)
    columns = row.get("columns", [])
    if not isinstance(columns, list) or not set(map(str, columns)) <= set(template["columns"]):
        problems.append(f"{where}: columns are not among those of the template")
    if row["coverage"] != "not_covered":
        problems += terms_problems(where, row, setting(template, row, "annual_rule"),
                                   data["items"])
    return problems


def shared_problems(code: str, rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """Direct rows whose item another single-item row of the template also names."""
    single = [(row["row"], row["coverage"], next(iter(row["terms"]))) for row in rows
              if isinstance(row.get("terms"), dict) and len(row["terms"]) == 1]
    counts = Counter(item for _, _, item in single)
    return [f"{code} row {row}: direct, but another row of the template also holds {item}"
            for row, coverage, item in single if coverage == "direct" and counts[item] > 1]


def template_problems(template: Mapping[str, Any], data: Mapping[str, Any]) -> list[str]:
    problem = check_data_contract.keys_problem(template, TEMPLATE_KEYS)
    code = str(template.get("code"))
    if problem is not None:
        return [f"{code}: {problem}"]
    columns, rows = template["columns"], template["rows"]
    if not isinstance(columns, dict) or not set(map(str, columns.values())) <= PERIODS:
        return [f"{code}: columns is not an object from column code to period"]
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return [f"{code}: rows is not a list of objects"]
    problems = settings_problems(code, template)
    if template["applies_to"] not in list(APPLIES_TO):
        problems.append(f"{code}: applies_to is not one of {', '.join(APPLIES_TO)}")
    if code in CODES:
        expected_columns, expected_rows = (text.split() for text in CODES[code])
        problems += codes_problems(f"{code} column", list(columns), expected_columns)
        problems += codes_problems(f"{code} row", [str(row.get("row")) for row in rows],
                                   expected_rows)
    found = [problem for row in rows
             for problem in row_problems(f"{code} row {row.get('row')}", template, row, data)]
    return problems + (found or shared_problems(code, rows))


def unused_problems(data: Mapping[str, Any], templates: Sequence[Mapping[str, Any]]) -> list[str]:
    rows = [row for template in templates for row in template["rows"]]
    used = {"items": {name for row in rows for name in row.get("terms", {})},
            "assumptions": {row.get("assumption") for row in rows},
            "reasons": {row.get("reason") for row in rows}}
    return [f"{key}: no row uses {name}" for key, names in used.items() for name in data[key]
            if name not in names]


def source_problems(root: Path, guideline: Mapping[str, str]) -> list[str]:
    try:
        lines = (root / SOURCES).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        return [f"{SOURCES.as_posix()}: cannot be read ({error})"]
    cell = f"| `{guideline['source']}` |"
    if any(line.startswith(cell) and guideline["sha256"] in line for line in lines):
        return []
    return [f"guideline: {SOURCES.as_posix()} has no row of {guideline['source']} with the "
            "SHA-256 of the map"]


def load(root: Path) -> EbaMap:
    """The map, and every problem of its content."""
    try:
        data = check_data_contract.strict_json((root / MAP).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return EbaMap(problems=[f"not valid UTF-8 JSON ({error})"])
    problems = top_problems(data)
    if problems:
        return EbaMap(problems=problems)
    templates = data["templates"]
    problems = codes_problems("template", [str(t.get("code")) for t in templates], list(CODES))
    for template in templates:
        problems += template_problems(template, data)
    return EbaMap(data, problems or unused_problems(data, templates))


def cell_texts(archive: zipfile.ZipFile, sheet: str, shared: Sequence[str]) -> list[list[str]]:
    """The non-empty cells of columns A to H of each row of a sheet, by position."""
    rows = []
    for row in ElementTree.fromstring(archive.read(sheet)).iter(f"{SHEET_XML}row"):
        cells = [""] * 8
        for cell in row.iter(f"{SHEET_XML}c"):
            letters = re.sub(r"[0-9]", "", cell.get("r", ""))
            text = "".join(part.text or "" for tag in ("v", "t")
                           for part in cell.iter(f"{SHEET_XML}{tag}"))
            if len(letters) == 1 and letters in "ABCDEFGH":
                text = shared[int(text)] if cell.get("t") == "s" and text else text
                cells["ABCDEFGH".index(letters)] = " ".join(text.split())
        rows.append(cells)
    return rows


def sheet_files(archive: zipfile.ZipFile) -> list[str]:
    """The sheet files in the order of the workbook, which their names do not give."""
    targets = {link.get("Id"): link.get("Target", "") for link in
               ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))}
    sheets = ElementTree.fromstring(archive.read("xl/workbook.xml")).iter(f"{SHEET_XML}sheet")
    found = [targets[sheet.get(SHEET_LINK)] for sheet in sheets]
    # A target is relative to xl/, unless it starts with a slash.
    return [target[1:] if target.startswith("/") else f"xl/{target}" for target in found]


def annex_templates(path: Path) -> dict[str, tuple[list[str], list[tuple[str, str, str]]]]:
    """Each template of the official file: column codes, and rows as code, heading, label."""
    found: dict[str, tuple[list[str], list[tuple[str, str, str]]]] = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        shared = ["".join(part.text or "" for part in item.iter(f"{SHEET_XML}t"))
                  for item in ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))] \
            if "xl/sharedStrings.xml" in names else []
        for sheet in sheet_files(archive):
            columns: list[str] = []
            rows: list[tuple[str, str, str]] = []
            heading = ""
            for cells in cell_texts(archive, sheet, shared):
                title = TEMPLATE_TITLE.match(cells[1])
                if title:
                    columns, rows, heading = [], [], ""
                    found["P" + title.group(1)] = (columns, rows)
                elif CODE.fullmatch(cells[1]):
                    rows.append((cells[1], heading, cells[2]))
                elif cells[2]:
                    heading = cells[2]
                elif not columns and not rows:
                    columns += [cell for cell in cells[3:] if CODE.fullmatch(cell)]
    return found


def annex_problems(eba_map: EbaMap, path: Path) -> list[str]:
    """The differences between the map and the official file."""
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != eba_map.data["guideline"]["sha256"]:
            return [f"annex: SHA-256 {digest} is not the one the map records"]
        official = annex_templates(path)
    except (OSError, ValueError, LookupError, zipfile.BadZipFile,
            ElementTree.ParseError) as error:
        return [f"annex: cannot be read ({error})"]
    problems = []
    if list(official) != [template["code"] for template in eba_map.templates]:
        problems.append(f"annex: its templates are {', '.join(official)}")
    for template in eba_map.templates:
        code = template["code"]
        columns, rows = official.get(code, ([], []))
        if columns != list(template["columns"]):
            problems.append(f"annex: {code} has the columns {' '.join(columns)}")
        mapped = [(row["row"], row.get("heading"), row["label"]) for row in template["rows"]]
        if len(rows) != len(mapped):
            problems.append(f"annex: {code} has {len(rows)} rows, the map {len(mapped)}")
        # A heading is compared where the map records one: elsewhere the label is enough.
        problems += [f"annex: {code} row {there[0]} reads {there[2]!r} under {there[1]!r}"
                     for here, there in zip(mapped, rows, strict=False)
                     if (here[0], here[2]) != (there[0], there[2])
                     or here[1] not in (None, there[1])]
    return problems


def check(root: Path, annex: Path | None = None) -> EbaMap:
    eba_map = load(root)
    if eba_map.problems:
        return eba_map
    eba_map.problems += source_problems(root, eba_map.data["guideline"])
    if annex is not None:
        eba_map.problems += annex_problems(eba_map, annex)
    return eba_map


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--annex", type=Path, metavar="FILE",
                        help="also compare the map with the official Annex II, an .xlsx file")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    eba_map = check(args.root.resolve(), args.annex)
    for problem in eba_map.problems:
        print(f"FAIL: {MAP.as_posix()}: {problem}")
    status = "FAIL" if eba_map.problems else "PASS"
    rows = sum(len(template["rows"]) for template in eba_map.templates) \
        if not eba_map.problems else 0
    compared = ", compared with the official file" if args.annex is not None else ""
    print(f"eba-map: {status} ({len(eba_map.problems)} problem(s), {rows} row(s){compared})")
    return 1 if eba_map.problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
