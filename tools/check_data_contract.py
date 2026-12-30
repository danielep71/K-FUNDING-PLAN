#!/usr/bin/env python3
"""Check the machine-readable data contract, and input files against it.

docs/methodology/data-contract.json lists the datasets the workbook reads and
the fields of each: type, unit or currency field, whether it is required, and
its allowed values or range (docs/methodology/DATA_CONTRACT.md, Machine-readable
contract). tools/render_docs.py renders the Datasets table and the field tables
of DATA_CONTRACT.md from it.

With no file named, this checks the contract itself. With --dataset DS-NN and
one or more files, it also validates each file against that dataset: it is the
reference validator for delimited text files, and every finding carries one of
the stable codes in CODES. tools/check_test_cases.py runs the same validator on
every variant file of a file-based case outside an invalid case. With --folder
DIR it validates a complete set: the file of every dataset that is not
illustrative, with the references from one file to another.

The validator checks the layout and the values of a file, and the rules that
its dataset declares: unique and complete keys, fields that belong to some rows
only, order, shares and references. It never checks what the values mean: no
calculation runs, and no balance is reconciled.
"""

from __future__ import annotations

import argparse
import codecs
import csv
import datetime
import io
import itertools
import json
import re
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = Path("docs/methodology/data-contract.json")
EBA_MAP = Path("docs/methodology/eba-map.json")
DEFAULT_ENCODING = "UTF-8"

# Each pattern must match a whole value (fullmatch): a quoted cell may hold a
# line break, which "$" would accept at its end. Digits are ASCII: \d and
# Decimal() would also accept other scripts' digits.
DATASET_ID = re.compile(r"DS-[0-9]+")
SNAKE = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*")
CURRENCY = re.compile(r"[A-Z]{3}")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
INTEGER = re.compile(r"[+-]?[0-9]+")
EBA_ROW = re.compile(r"P[0-9]{2}\.[0-9]{2} [0-9]{3,4}")

CONTRACT_KEYS = frozenset({"schema_version", "kind", "datasets"})
DATASET_KEYS = frozenset({"id", "illustrative", "description", "provider", "frequency",
                          "granularity", "source", "encoding", "delimiter",
                          "decimal_separator", "fields"})
FIELD_KEYS = frozenset({"name", "type", "unit", "required", "allowed", "notes"})
# Named lists of values, and the rules of a dataset: both optional.
OPTIONAL_CONTRACT_KEYS = frozenset({"lists"})
OPTIONAL_DATASET_KEYS = frozenset({"rules"})
# Required for each field of a dataset that is not illustrative.
FIELD_META_KEYS = frozenset({"eba", "origin", "aggregation"})
ORIGINS = {
    "model": "Set by the model",
    "bank": "Given by the bank",
    "contractual": "Contractual",
    "derived": "Derived from other data",
    "estimated": "Estimated",
    "assumption": "Assumption of the assessment",
}
# The annual rules of the EBA map, and those of a value that has no year.
AGGREGATIONS = {
    "identifies": "Identifies the row",
    "fixed": "One value, not by month",
    "year_end": "Value at year end",
    "year_sum": "Sum of the months of the year",
    "year_end_weighted": "Average rate, weighted by the balances at year end",
    "monthly": "Used by month only",
}
# A field whose EBA row is the one of the item, or of its flow or rate, in the EBA map.
EBA_BY_ITEM = "item"
RULE_KEYS: dict[str, frozenset[str]] = {
    "one_row": frozenset(),
    "unique": frozenset({"fields"}),
    "complete": frozenset({"fields"}),
    "applies": frozenset({"fields", "when"}),
    "required_when": frozenset({"fields", "when"}),
    "order": frozenset({"low", "high", "strict"}),
    "sum": frozenset({"field", "by", "total"}),
    "reference": frozenset({"field", "dataset", "to"}),
}
# The texts rendered into the cells of a Markdown table.
CELL_KEYS = ("description", "provider", "frequency", "granularity", "source")
TYPES = frozenset({"text", "integer", "decimal", "date", "boolean", "currency"})
VALUE_TYPES = frozenset({"text", "integer", "date", "currency"})
RANGE_TYPES = frozenset({"integer", "decimal"})
DECIMAL_SEPARATORS = frozenset({".", ","})
# How each type is shown in the field tables of DATA_CONTRACT.md.
TYPE_NAMES = {"text": "Text", "integer": "Integer", "decimal": "Decimal",
              "date": "Date, `YYYY-MM-DD`", "boolean": "`true` or `false`",
              "currency": "Currency code, ISO 4217"}

# The finding codes of the validator. A code is never reused for another meaning.
CODES: dict[str, str] = {
    "DC-ENCODING": "The file does not decode in the dataset's encoding",
    "DC-SYNTAX": "The file is not readable as delimited text, such as a quote left open",
    "DC-HEADER": "The file has no header row",
    "DC-DUPLICATE-COLUMN": "The header names a column twice",
    "DC-UNKNOWN-COLUMN": "The header names a column that is not a field of the dataset",
    "DC-MISSING-COLUMN": "A required field has no column",
    "DC-CELL-COUNT": "A row, a blank line included, has more or fewer cells than the header",
    "DC-REQUIRED": "A required field is empty",
    "DC-TYPE": "A value is not of its field's type",
    "DC-VALUE": "A value is not one of its field's allowed values",
    "DC-RANGE": "A number is outside its field's range",
    "DC-CURRENCY": "An amount is given without a currency in its currency field",
    "DC-FILE": "A dataset of the set has no file, or a file belongs to no dataset",
    "DC-DUPLICATE-KEY": "Two rows have the same key, or a dataset of one row has more",
    "DC-INCOMPLETE": "A row that the dataset must have is missing",
    "DC-NOT-APPLICABLE": "A value is given in a row where its field has no meaning",
    "DC-ORDER": "Two values of a row are in the wrong order",
    "DC-SUM": "The shares of a group do not add up to their total",
    "DC-REFERENCE": "A value is not in the dataset that it refers to",
}
# The findings after which the rows of a file cannot be compared with one another.
LAYOUT_CODES = frozenset({"DC-ENCODING", "DC-SYNTAX", "DC-HEADER", "DC-DUPLICATE-COLUMN",
                          "DC-UNKNOWN-COLUMN", "DC-MISSING-COLUMN", "DC-CELL-COUNT"})
# The findings that say that data are missing. Every other one says that data are wrong.
MISSING_DATA = frozenset({"DC-FILE", "DC-HEADER", "DC-MISSING-COLUMN", "DC-REQUIRED",
                          "DC-CURRENCY", "DC-INCOMPLETE"})


def outcome(code: str) -> str:
    """What the workbook reports for a finding."""
    return "INCOMPLETE DATA" if code in MISSING_DATA else "INVALID INPUT"


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    # A unit stated as text, or the field that holds the currency of an amount.
    unit: str | None
    currency_field: str | None
    required: bool
    values: tuple[str, ...] | None
    minimum: Decimal | None
    maximum: Decimal | None
    notes: str
    # The named list that holds the allowed values, if one does.
    values_list: str | None = None
    # "item", the codes of EBA rows, or none for a field outside the EBA templates.
    eba: str | tuple[str, ...] | None = None
    origin: str | None = None
    aggregation: str | None = None


@dataclass(frozen=True)
class Condition:
    """The rows that a rule concerns: a field has one of some values, or is at least one."""

    field: str
    values: tuple[str, ...] | None
    values_list: str | None
    minimum: Decimal | None

    def holds(self, row: Mapping[str, str]) -> bool:
        text = row.get(self.field, "")
        if self.values is not None:
            return text in self.values
        return bool(INTEGER.fullmatch(text)) and Decimal(text) >= (self.minimum or 0)


@dataclass(frozen=True)
class Rule:
    kind: str
    # The fields it concerns: low then high for an order, the summed field for a sum.
    fields: tuple[str, ...]
    # The conditions that must all hold; none for a rule about every row.
    when: tuple[Condition, ...] = ()
    strict: bool = False
    by: tuple[str, ...] = ()
    total: Decimal = Decimal(1)
    dataset: str = ""
    to: str = ""


@dataclass(frozen=True)
class Dataset:
    id: str
    illustrative: bool
    description: str
    provider: str
    frequency: str
    granularity: str
    # A file name, with an extension, or a sheet name, without one.
    source: str
    encoding: str | None
    # None for a sheet, or for a file that is not delimited text.
    delimiter: str | None
    decimal_separator: str | None
    fields: tuple[Field, ...]
    rules: tuple[Rule, ...] = ()

    @property
    def is_file(self) -> bool:
        return "." in self.source

    @property
    def validated(self) -> bool:
        """Whether the reference validator reads it: a delimited text file."""
        return self.delimiter is not None


@dataclass(frozen=True)
class Finding:
    code: str
    line: int | None
    message: str

    def __str__(self) -> str:
        where = f"line {self.line}: " if self.line is not None else ""
        return f"{where}{self.code}: {self.message}"


# ---------------------------------------------------------------------------
# The contract.

def strict_json(text: str) -> Any:
    """Parse JSON without duplicate keys or non-finite numbers; decimals stay exact."""

    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result

    def no_constants(name: str) -> None:
        raise ValueError(f"non-standard number {name}")

    def finite(text: str) -> Decimal:
        value = Decimal(text)
        if not value.is_finite():
            raise ValueError(f"number {text} is not finite")
        return value

    return json.loads(text, object_pairs_hook=no_duplicates, parse_constant=no_constants,
                      parse_float=finite)


def keys_problem(data: Mapping[str, Any], allowed: frozenset[str],
                 optional: frozenset[str] = frozenset()) -> str | None:
    missing = sorted(allowed - data.keys())
    unknown = sorted(data.keys() - allowed - optional)
    parts = ([f"missing {', '.join(missing)}"] if missing else []) + (
        [f"unknown {', '.join(unknown)}"] if unknown else [])
    return "; ".join(parts) or None


def is_cell_text(value: object) -> bool:
    """A non-empty text that fits in one Markdown table cell."""
    return isinstance(value, str) and value.strip() != "" and not set(value) & set("|\r\n")


def is_number(value: object) -> bool:
    return isinstance(value, (int, Decimal)) and not isinstance(value, bool)


def parse_unit(unit: object, where: str,
               problems: list[str]) -> tuple[str | None, str | None]:
    """A unit text, or {"currency_field": name}; return (text, currency field)."""
    if unit is None:
        return None, None
    if is_cell_text(unit):
        assert isinstance(unit, str)
        return unit, None
    if isinstance(unit, dict) and set(unit) == {"currency_field"} and \
            isinstance(unit["currency_field"], str):
        return None, unit["currency_field"]
    problems.append(f"{where}: unit is not null, a text or {{\"currency_field\": name}}")
    return None, None


def parse_allowed(allowed: object, kind: object, where: str, problems: list[str]
                  ) -> tuple[tuple[str, ...] | None, Decimal | None, Decimal | None]:
    """Allowed values ({"values": [...]}) or a range ({"min": x, "max": y}), or null."""
    if allowed is None:
        return None, None, None
    if isinstance(allowed, dict) and set(allowed) == {"values"}:
        values = allowed["values"]
        if kind not in VALUE_TYPES:
            problems.append(f"{where}: allowed values need a type of "
                            f"{', '.join(sorted(VALUE_TYPES))}")
        elif not isinstance(values, list) or not values or \
                not all(is_cell_text(value) for value in values) or \
                len(set(values)) != len(values):
            problems.append(f"{where}: allowed values are not a non-empty list of distinct "
                            "texts")
        else:
            return tuple(values), None, None
        return None, None, None
    if isinstance(allowed, dict) and allowed and set(allowed) <= {"min", "max"}:
        bounds = [allowed.get("min"), allowed.get("max")]
        if kind not in RANGE_TYPES:
            problems.append(f"{where}: a range needs the type integer or decimal")
        elif not all(bound is None or is_number(bound) for bound in bounds):
            problems.append(f"{where}: the range's min and max are not numbers")
        else:
            low, high = (None if bound is None else Decimal(bound) for bound in bounds)
            if low is not None and high is not None and low > high:
                problems.append(f"{where}: the range's min is above its max")
            return None, low, high
        return None, None, None
    problems.append(f"{where}: allowed is not null, {{\"values\": [...]}} or "
                    "{\"min\": x, \"max\": y}")
    return None, None, None


def named_values(data: object, lists: Mapping[str, tuple[str, ...]]) -> object:
    """An object whose "list" names a list, with the "values" of that list in its place."""
    if isinstance(data, dict) and isinstance(data.get("list"), str) and data["list"] in lists:
        return {**{key: value for key, value in data.items() if key != "list"},
                "values": list(lists[data["list"]])}
    return data


def list_name(data: object) -> str | None:
    return data.get("list") if isinstance(data, dict) else None


def parse_lists(data: object, problems: list[str]) -> dict[str, tuple[str, ...]]:
    """The named lists of values that fields and rules share."""
    if not isinstance(data, dict):
        problems.append("lists is not an object")
        return {}
    lists = {}
    for name, values in data.items():
        if not SNAKE.fullmatch(name) or not isinstance(values, list) or not values or \
                not all(is_cell_text(value) for value in values) or \
                len(set(values)) != len(values):
            problems.append(f"lists: {name!r} is not a snake-case name of a non-empty list of "
                            "distinct texts")
        else:
            lists[name] = tuple(values)
    return lists


def meta_problems(data: Mapping[str, Any], where: str) -> list[str]:
    """The EBA row, the origin and the annual rule of a field."""
    problems = []
    eba = data.get("eba")
    if eba is not None and eba != EBA_BY_ITEM and not (
            isinstance(eba, list) and eba
            and all(isinstance(code, str) and EBA_ROW.fullmatch(code) for code in eba)):
        problems.append(f"{where}: eba is not null, {EBA_BY_ITEM!r} or a list of codes such as "
                        "'P01.01 010'")
    for key, known in (("origin", ORIGINS), ("aggregation", AGGREGATIONS)):
        if key in data and data[key] not in list(known):
            problems.append(f"{where}: {key} is not one of {', '.join(known)}")
    return problems


def parse_field(data: object, where: str, problems: list[str],
                lists: Mapping[str, tuple[str, ...]], meta: bool) -> Field | None:
    if not isinstance(data, dict):
        problems.append(f"{where}: is not an object")
        return None
    if problem := keys_problem(data, FIELD_KEYS | (FIELD_META_KEYS if meta else frozenset()),
                               FIELD_META_KEYS):
        problems.append(f"{where}: {problem}")
        return None
    before = len(problems)
    problems += meta_problems(data, where)
    name, kind = data["name"], data["type"]
    if not isinstance(name, str) or not SNAKE.fullmatch(name):
        problems.append(f"{where}: name {name!r} is not lower snake case")
    if kind not in TYPES:
        problems.append(f"{where}: type {kind!r} is not one of {', '.join(sorted(TYPES))}")
    unit, currency_field = parse_unit(data["unit"], where, problems)
    if not isinstance(data["required"], bool):
        problems.append(f"{where}: required is not true or false")
    values, minimum, maximum = parse_allowed(named_values(data["allowed"], lists), kind,
                                             where, problems)
    notes = data["notes"]
    if not isinstance(notes, str) or set(notes) & set("|\r\n"):
        problems.append(f"{where}: notes is not a text for one table cell")
    if len(problems) > before:
        return None
    eba = data.get("eba")
    return Field(name, kind, unit, currency_field, data["required"], values, minimum, maximum,
                 notes, list_name(data["allowed"]), tuple(eba) if isinstance(eba, list) else eba,
                 data.get("origin"), data.get("aggregation"))


def parse_condition(data: object, fields: Mapping[str, Field], where: str,
                    problems: list[str], lists: Mapping[str, tuple[str, ...]]
                    ) -> Condition | None:
    named = named_values(data, lists)
    if not isinstance(named, dict) or named.get("field") not in list(fields) or \
            set(named) not in ({"field", "values"}, {"field", "min"}):
        problems.append(f"{where}: when is not a field of the dataset with values, a known list "
                        "or min")
        return None
    target = fields[named["field"]]
    if "min" in named:
        if target.type != "integer" or not is_number(named["min"]):
            problems.append(f"{where}: when has a min, which needs an integer field and a number")
            return None
        return Condition(target.name, None, None, Decimal(named["min"]))
    values = named["values"]
    known = target.values if target.type != "boolean" else ("true", "false")
    if not isinstance(values, list) or not values or known is None or \
            not all(value in known for value in values):
        problems.append(f"{where}: when has values that {target.name} does not allow")
        return None
    return Condition(target.name, tuple(values), list_name(data), None)


def rule_fields(data: Mapping[str, Any]) -> list[object]:
    """The fields that a rule concerns, in the order of Rule.fields."""
    if data["kind"] == "one_row":
        return []
    if "fields" in data:
        return list(data["fields"]) if isinstance(data["fields"], list) else []
    return [data["low"], data["high"]] if "low" in data else [data["field"]]


def rule_type_problem(kind: str, targets: Sequence[Field]) -> str | None:
    """Why the fields of a rule are not of a type that it can read."""
    types = {target.type for target in targets}
    if kind == "complete" and any(
            target.values is None and (target.type != "integer" or target.minimum is None
                                       or target.maximum is None) for target in targets):
        return "complete needs fields with allowed values or an integer range"
    if kind in ("unique", "complete", "reference") and not all(t.required for t in targets):
        return f"{kind} needs required fields"
    if kind == "order" and types not in ({"date"}, {"decimal"}, {"integer"}):
        return "order needs two dates or two numbers of one type"
    if kind == "sum" and types != {"decimal"}:
        return "sum needs a decimal field"
    return None


def parse_rule(data: object, fields: Mapping[str, Field], where: str, problems: list[str],
               lists: Mapping[str, tuple[str, ...]]) -> Rule | None:
    kind = data.get("kind") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(kind, str) or kind not in RULE_KEYS:
        problems.append(f"{where}: kind is not one of {', '.join(RULE_KEYS)}")
        return None
    if problem := keys_problem(data, RULE_KEYS[kind] | {"kind"}):
        problems.append(f"{where}: {problem}")
        return None
    names, by = rule_fields(data), data.get("by", [])
    if not names and kind != "one_row" or not isinstance(by, list) or \
            not all(isinstance(name, str) and name in fields for name in [*names, *by]):
        problems.append(f"{where}: names a field that the dataset does not have")
        return None
    targets = [fields[str(name)] for name in names]
    if problem := rule_type_problem(kind, targets):
        problems.append(f"{where}: {problem}")
        return None
    when = []
    if "when" in data:
        # One condition, or a list of conditions that must all hold.
        items = data["when"] if isinstance(data["when"], list) and data["when"] else [data["when"]]
        when = [parse_condition(item, fields, where, problems, lists) for item in items]
        if any(target.required for target in targets):
            problems.append(f"{where}: {kind} needs fields that are not required in every row")
    if not isinstance(data.get("strict", False), bool) or not is_number(data.get("total", 1)):
        problems.append(f"{where}: strict is not true or false, or total is not a number")
        return None
    return Rule(kind, tuple(target.name for target in targets),
                tuple(item for item in when if item is not None), data.get("strict", False),
                tuple(by), Decimal(data.get("total", 1)), str(data.get("dataset", "")),
                str(data.get("to", "")))


def format_problems(data: Mapping[str, Any], file: bool, where: str) -> list[str]:
    """The encoding, delimiter and decimal separator of a dataset's file or sheet."""
    problems = []
    encoding, delimiter, separator = (data["encoding"], data["delimiter"],
                                      data["decimal_separator"])
    if encoding is not None and (not isinstance(encoding, str) or not file):
        problems.append(f"{where}: encoding is a codec name for a file, null for a sheet")
    elif encoding is not None:
        try:
            codecs.lookup(encoding)
        except LookupError:
            problems.append(f"{where}: encoding {encoding!r} is not a Python codec name")
    if delimiter is None:
        if separator is not None:
            problems.append(f"{where}: decimal_separator is null without a delimiter")
        return problems
    if not file or not isinstance(delimiter, str) or len(delimiter) != 1 or \
            delimiter in "`\"\r\n":
        problems.append(f"{where}: delimiter is one character for a delimited file, or null")
    elif separator not in DECIMAL_SEPARATORS or separator == delimiter:
        problems.append(f"{where}: decimal_separator is . or , and differs from the delimiter")
    return problems


def currency_problems(fields: Sequence[Field], where: str) -> list[str]:
    """Each currency field an amount names is a currency field of the dataset."""
    kinds = {field.name: field.type for field in fields}
    return [f"{where}: field {field.name} names the currency field {field.currency_field!r}, "
            "which is not a currency field of the dataset"
            for field in fields if field.currency_field is not None
            and kinds.get(field.currency_field) != "currency"]


def parse_dataset(data: object, where: str, problems: list[str],
                  lists: Mapping[str, tuple[str, ...]]) -> Dataset | None:
    if not isinstance(data, dict):
        problems.append(f"{where}: is not an object")
        return None
    if problem := keys_problem(data, DATASET_KEYS, OPTIONAL_DATASET_KEYS):
        problems.append(f"{where}: {problem}")
        return None
    before = len(problems)
    if not isinstance(data["id"], str) or not DATASET_ID.fullmatch(data["id"]):
        problems.append(f"{where}: id {data['id']!r} is not a DS- ID")
    if not isinstance(data["illustrative"], bool):
        problems.append(f"{where}: illustrative is not true or false")
    problems += [f"{where}: {key} is not a text for one table cell" for key in CELL_KEYS
                 if not is_cell_text(data[key])]
    if "`" in str(data["source"]):
        problems.append(f"{where}: source holds a backtick")
    problems += format_problems(data, "." in str(data["source"]), where)
    items = data["fields"]
    if not isinstance(items, list) or not items:
        problems.append(f"{where}: fields is not a non-empty list")
        items = []
    meta = data["illustrative"] is False
    fields = [parse_field(item, f"{where}.fields[{index}]", problems, lists, meta)
              for index, item in enumerate(items)]
    valid = [field for field in fields if field is not None]
    names = [field.name for field in valid]
    problems += [f"{where}: field {name} appears twice" for name in sorted(set(names))
                 if names.count(name) > 1]
    problems += currency_problems(valid, where)
    items = data.get("rules", [])
    if not isinstance(items, list):
        problems.append(f"{where}: rules is not a list")
        items = []
    # A field with a problem of its own is unknown to the rules, so they wait for it.
    rules = [] if len(problems) > before else [
        parse_rule(item, {field.name: field for field in valid}, f"{where}.rules[{index}]",
                   problems, lists) for index, item in enumerate(items)]
    if len(problems) > before:
        return None
    return Dataset(data["id"], data["illustrative"], data["description"], data["provider"],
                   data["frequency"], data["granularity"], data["source"], data["encoding"],
                   data["delimiter"], data["decimal_separator"], tuple(valid),
                   tuple(rule for rule in rules if rule is not None))


def reference_problems(datasets: Sequence[Dataset]) -> list[str]:
    """Each reference names a required field of another dataset that the validator reads."""
    known = {(dataset.id, field.name) for dataset in datasets if dataset.validated
             for field in dataset.fields if field.required}
    return [f"{dataset.id}: refers to {rule.dataset}.{rule.to}, which is not a required field "
            "of a delimited-file dataset"
            for dataset in datasets for rule in dataset.rules
            if rule.kind == "reference" and (rule.dataset, rule.to) not in known]


def parse(data: object) -> tuple[list[Dataset], list[str]]:
    """The datasets of a parsed contract, and its problems; no dataset when it has any."""
    if not isinstance(data, dict):
        return [], ["is not an object"]
    if problem := keys_problem(data, CONTRACT_KEYS, OPTIONAL_CONTRACT_KEYS):
        return [], [problem]
    problems: list[str] = []
    lists = parse_lists(data.get("lists", {}), problems)
    if data["schema_version"] != 1 or data["kind"] != "data-contract":
        problems.append("envelope does not match: schema_version 1, kind 'data-contract'")
    items = data["datasets"]
    if not isinstance(items, list) or not items:
        return [], [*problems, "datasets is not a non-empty list"]
    datasets = [parse_dataset(item, f"datasets[{index}]", problems, lists)
                for index, item in enumerate(items)]
    valid = [dataset for dataset in datasets if dataset is not None]
    for key in ("id", "source"):
        seen = [getattr(dataset, key) for dataset in valid]
        problems += [f"{key} {value} appears in two datasets" for value in sorted(set(seen))
                     if seen.count(value) > 1]
    problems += reference_problems(valid) if not problems else []
    return ([] if problems else valid), problems


def eba_problems(root: Path, datasets: Sequence[Dataset]) -> list[str]:
    """The EBA rows that the fields name and the EBA map does not hold."""
    named = [(f"{dataset.id}.{field.name}", code) for dataset in datasets
             for field in dataset.fields if isinstance(field.eba, tuple) for code in field.eba]
    if not named:
        return []
    try:
        data = strict_json((root / EBA_MAP).read_text(encoding="utf-8"))
        rows = {f"{template['code']} {row['row']}" for template in data["templates"]
                for row in template["rows"] if row["coverage"] != "not_covered"}
    except (OSError, UnicodeDecodeError, ValueError, LookupError, TypeError) as error:
        return [f"{EBA_MAP.as_posix()}: cannot be read ({error})"]
    return [f"{CONTRACT.as_posix()}: {where}: {code} is not a row that the EBA map covers"
            for where, code in named if code not in rows]


def load(root: Path) -> tuple[list[Dataset], list[str]]:
    """Read the contract under root; each problem is prefixed with its path."""
    path = root / CONTRACT
    where = CONTRACT.as_posix()
    if not path.is_file():
        return [], [f"{where}: is missing"]
    try:
        data = strict_json(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return [], [f"{where}: not valid UTF-8 JSON ({error})"]
    datasets, problems = parse(data)
    return datasets, [f"{where}: {problem}" for problem in problems]


def unit_text(field: Field) -> str:
    """A field's unit or currency as the field tables show it."""
    if field.currency_field is not None:
        return f"Currency in field `{field.currency_field}`"
    return field.unit or "—"


def allowed_text(field: Field) -> str:
    """A field's allowed values or inclusive range as the field tables show it."""
    if field.values_list is not None:
        return f"List `{field.values_list}`"
    if field.values is not None:
        return ", ".join(f"`{value}`" for value in field.values)
    if field.minimum is not None and field.maximum is not None:
        return f"{field.minimum} to {field.maximum}"
    if field.minimum is not None:
        return f"≥ {field.minimum}"
    if field.maximum is not None:
        return f"≤ {field.maximum}"
    return "Any"


def eba_text(field: Field) -> str:
    """The EBA rows of a field, as the field tables show them."""
    if field.eba == EBA_BY_ITEM:
        return "Row of the item"
    return ", ".join(f"`{code}`" for code in field.eba or ()) or "—"


def conditions_text(when: Sequence[Condition]) -> str:
    return " and ".join(condition_text(item) for item in when)


def condition_text(when: Condition) -> str:
    if when.minimum is not None:
        return f"`{when.field}` is {when.minimum} or more"
    if when.values_list is not None:
        return f"`{when.field}` is in the list `{when.values_list}`"
    values = " or ".join(f"`{value}`" for value in when.values or ())
    return f"`{when.field}` is {values}"


def rule_text(rule: Rule) -> str:
    """A rule of a dataset as one sentence."""
    if rule.kind == "one_row":
        return "Exactly one row."
    names = [f"`{name}`" for name in rule.fields]
    fields = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
    if rule.kind == "unique":
        return f"No two rows have the same {fields}."
    if rule.kind == "complete":
        return f"One row for each {' and '.join(names)}, and none missing."
    if rule.kind == "order":
        low, high = names
        return f"{low} is {'below' if rule.strict else 'not above'} {high}, when both are given."
    if rule.kind == "sum":
        return (f"{fields} adds up to {rule.total} for each "
                f"{' and '.join(f'`{name}`' for name in rule.by)}.")
    if rule.kind == "reference":
        return f"{fields} is one of `{rule.dataset}.{rule.to}`."
    ending = ", and empty in every other row" if rule.kind == "applies" else ""
    return f"{fields}: required when {conditions_text(rule.when)}{ending}."


# ---------------------------------------------------------------------------
# The reference validator.

def is_date(value: object) -> bool:
    """Whether the value is a real calendar date written YYYY-MM-DD."""
    if not isinstance(value, str) or not DATE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def number(text: str, field: Field, separator: str) -> Decimal | None:
    """The value of an integer or decimal cell, or None when it is not one."""
    if field.type == "integer":
        return Decimal(text) if INTEGER.fullmatch(text) else None
    # Only a full match reaches Decimal(), which would accept surrounding blanks.
    pattern = rf"[+-]?[0-9]+(?:{re.escape(separator)}[0-9]+)?"
    return Decimal(text.replace(separator, ".")) if re.fullmatch(pattern, text) else None


def value_findings(text: str, field: Field, separator: str, line: int) -> list[Finding]:
    """Check one non-empty cell against its field's type and allowed values or range."""
    shown = f"field {field.name} value {text!r}"
    if field.type in RANGE_TYPES:
        value = number(text, field, separator)
        if value is None:
            return [Finding("DC-TYPE", line, f"{shown} is not {field.type}")]
        if (field.minimum is not None and value < field.minimum) or \
                (field.maximum is not None and value > field.maximum):
            return [Finding("DC-RANGE", line, f"{shown} is not {allowed_text(field)}")]
    valid = {"date": is_date(text), "boolean": text in ("true", "false"),
             "currency": bool(CURRENCY.fullmatch(text))}.get(field.type, True)
    if not valid:
        return [Finding("DC-TYPE", line, f"{shown} is not {field.type}")]
    if field.values is not None and text not in field.values:
        return [Finding("DC-VALUE", line, f"{shown} is not one of "
                                          f"{', '.join(field.values)}")]
    return []


def header_findings(header: Sequence[str], dataset: Dataset) -> list[Finding]:
    names = {field.name for field in dataset.fields}
    findings = [Finding("DC-DUPLICATE-COLUMN", 1, f"column {name!r} appears twice")
                for name in sorted(set(header)) if header.count(name) > 1]
    findings += [Finding("DC-UNKNOWN-COLUMN", 1, f"column {name!r} is not a field of "
                                                 f"{dataset.id}")
                 for name in dict.fromkeys(header) if name not in names]
    findings += [Finding("DC-MISSING-COLUMN", 1, f"required field {field.name} has no column")
                 for field in dataset.fields if field.required and field.name not in header]
    return findings


def row_findings(row: Mapping[str, str], dataset: Dataset, line: int) -> list[Finding]:
    """Check the cells of one row, by field name."""
    findings = []
    separator = dataset.decimal_separator or "."
    required = {field.name for field in dataset.fields if field.required}
    for field in dataset.fields:
        text = row.get(field.name, "")
        if text == "":
            if field.required and field.name in row:
                findings.append(Finding("DC-REQUIRED", line, f"required field {field.name} "
                                                             "is empty"))
            continue
        findings += value_findings(text, field, separator, line)
        currency = field.currency_field
        if currency is not None and currency not in required and row.get(currency, "") == "":
            findings.append(Finding("DC-CURRENCY", line, f"field {field.name} has no currency "
                                                         f"in field {currency}"))
    return findings


Row = tuple[int, dict[str, str]]


def condition_findings(rule: Rule, rows: Sequence[Row]) -> Iterator[Finding]:
    """Fields that a condition requires, or that have no meaning where it does not hold."""
    for line, row in rows:
        held = all(item.holds(row) for item in rule.when)
        for name in rule.fields:
            empty = row.get(name, "") == ""
            if held and empty:
                yield Finding("DC-REQUIRED", line, f"field {name} is empty, and "
                                                   f"{conditions_text(rule.when)}")
            elif not held and not empty and rule.kind == "applies":
                yield Finding("DC-NOT-APPLICABLE", line,
                              f"field {name} has a value, and applies only when "
                              f"{conditions_text(rule.when)}")


def expected_values(target: Field) -> list[str]:
    """Every value that a field of a complete key takes."""
    if target.values is not None:
        return list(target.values)
    assert target.minimum is not None and target.maximum is not None
    return [str(value) for value in range(int(target.minimum), int(target.maximum) + 1)]


def key_findings(rule: Rule, dataset: Dataset, rows: Sequence[Row]) -> Iterator[Finding]:
    """Keys held twice, and for a complete key those that no row has."""
    fields = {field.name: field for field in dataset.fields}
    seen: set[tuple[str, ...]] = set()
    for line, row in rows:
        # An integer is one key however it is written, such as 1, 01 or +1.
        key = tuple(str(int(row[name])) if fields[name].type == "integer"
                    and INTEGER.fullmatch(row.get(name, "")) else row.get(name, "")
                    for name in rule.fields)
        if key in seen:
            yield Finding("DC-DUPLICATE-KEY", line, f"{', '.join(rule.fields)} "
                                                    f"{', '.join(key)!r} is on an earlier row")
        seen.add(key)
    if rule.kind == "complete":
        for expected in itertools.product(*(expected_values(fields[name])
                                            for name in rule.fields)):
            if expected not in seen:
                yield Finding("DC-INCOMPLETE", None, f"no row for {', '.join(rule.fields)} "
                                                     f"{', '.join(expected)!r}")


def one_row_findings(rows: Sequence[Row]) -> Iterator[Finding]:
    if not rows:
        yield Finding("DC-INCOMPLETE", None, "the dataset needs one row and has none")
    for line, _ in rows[1:]:
        yield Finding("DC-DUPLICATE-KEY", line, "the dataset holds one row only")


def order_findings(rule: Rule, dataset: Dataset, rows: Sequence[Row]) -> Iterator[Finding]:
    low, high = (next(field for field in dataset.fields if field.name == name)
                 for name in rule.fields)
    separator = dataset.decimal_separator or "."
    for line, row in rows:
        texts = row.get(low.name, ""), row.get(high.name, "")
        if low.type == "date":
            wrong = all(map(is_date, texts)) and (
                texts[0] > texts[1] or rule.strict and texts[0] == texts[1])
        else:
            first, second = number(texts[0], low, separator), number(texts[1], high, separator)
            wrong = first is not None and second is not None and (
                first > second or rule.strict and first == second)
        if wrong:
            yield Finding("DC-ORDER", line, f"{low.name} {texts[0]!r} is not "
                                            f"{'below' if rule.strict else 'at most'} "
                                            f"{high.name} {texts[1]!r}")


def sum_findings(rule: Rule, dataset: Dataset, rows: Sequence[Row]) -> Iterator[Finding]:
    target = next(field for field in dataset.fields if field.name == rule.fields[0])
    totals: dict[tuple[str, ...], Decimal] = {}
    for _, row in rows:
        value = number(row.get(target.name, ""), target, dataset.decimal_separator or ".")
        group = tuple(row.get(name, "") for name in rule.by)
        totals[group] = totals.get(group, Decimal(0)) + (value or 0)
    for group, total in totals.items():
        if total != rule.total:
            yield Finding("DC-SUM", None, f"{target.name} of {', '.join(group)!r} adds up to "
                                          f"{total}, not {rule.total}")


def rule_findings(dataset: Dataset, rows: Sequence[Row]) -> list[Finding]:
    """The findings of the rules that one file can answer; references need the other files."""
    findings: list[Finding] = []
    for rule in dataset.rules:
        if rule.when:
            findings += condition_findings(rule, rows)
        elif rule.kind == "one_row":
            findings += one_row_findings(rows)
        elif rule.kind in ("unique", "complete"):
            findings += key_findings(rule, dataset, rows)
        elif rule.kind == "order":
            findings += order_findings(rule, dataset, rows)
        elif rule.kind == "sum":
            findings += sum_findings(rule, dataset, rows)
    return findings


def validate_text(text: str, dataset: Dataset) -> list[Finding]:
    """The findings of decoded delimited text."""
    return read_text(text, dataset)[0]


def read_text(text: str, dataset: Dataset) -> tuple[list[Finding], list[Row]]:
    """Validate decoded delimited text: a header row of field names, then one row per record.

    Columns may come in any order; an empty cell is a missing value. Line
    endings, LF or CRLF, are both read; a cell may be quoted with double quotes.
    """
    assert dataset.delimiter is not None, "only a delimited text file is validated"
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=dataset.delimiter,
                        strict=True)
    findings: list[Finding] = []
    header: list[str] | None = None
    rows: list[Row] = []
    try:
        for cells in reader:
            line = reader.line_num
            if header is None:
                header = cells
                findings += header_findings(header, dataset)
            elif len(cells) != len(header):
                findings.append(Finding("DC-CELL-COUNT", line, f"{len(cells)} cell(s), the "
                                                               f"header has {len(header)}"))
            else:
                columns = dict(reversed(list(zip(header, cells, strict=True))))
                findings += row_findings(columns, dataset, line)
                rows.append((line, columns))
    except csv.Error as error:
        findings.append(Finding("DC-SYNTAX", reader.line_num, str(error)))
    if header is None and not any(finding.code == "DC-SYNTAX" for finding in findings):
        findings.append(Finding("DC-HEADER", None, "the file is empty"))
    # The rules read whole rows and columns: a broken layout is reported alone.
    if not {finding.code for finding in findings} & LAYOUT_CODES:
        findings += rule_findings(dataset, rows)
    return findings, rows


def validate_bytes(data: bytes, dataset: Dataset) -> list[Finding]:
    """Decode a file in its dataset's encoding, then validate it."""
    return read_bytes(data, dataset)[0]


def read_bytes(data: bytes, dataset: Dataset) -> tuple[list[Finding], list[Row]]:
    encoding = dataset.encoding or DEFAULT_ENCODING
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError as error:
        return [Finding("DC-ENCODING", None, f"is not {encoding} ({error.reason} at byte "
                                             f"{error.start})")], []
    return read_text(text, dataset)


def reference_findings(datasets: Sequence[Dataset],
                       rows: Mapping[str, Sequence[Row]]) -> Iterator[tuple[str, Finding]]:
    for dataset in datasets:
        for rule in dataset.rules:
            if rule.kind != "reference" or not {dataset.id, rule.dataset} <= rows.keys():
                continue
            known = {row.get(rule.to, "") for _, row in rows[rule.dataset]}
            name = rule.fields[0]
            yield from ((dataset.source, Finding(
                "DC-REFERENCE", line, f"{name} {row[name]!r} is not in {rule.dataset}.{rule.to}"))
                for line, row in rows[dataset.id] if row.get(name, "") not in known | {""})


def validate_set(files: Mapping[str, bytes],
                 datasets: Sequence[Dataset]) -> list[tuple[str, Finding]]:
    """Validate a complete set: file names with their content, and each finding with its file."""
    wanted = [dataset for dataset in datasets if dataset.validated and not dataset.illustrative]
    sources = {dataset.source for dataset in wanted}
    found = [(name, Finding("DC-FILE", None, "is the file of no dataset"))
             for name in sorted(files) if name not in sources]
    rows: dict[str, Sequence[Row]] = {}
    for dataset in wanted:
        if dataset.source not in files:
            found.append((dataset.source, Finding("DC-FILE", None, f"the file of {dataset.id} "
                                                                   "is missing")))
            continue
        findings, read = read_bytes(files[dataset.source], dataset)
        found += [(dataset.source, finding) for finding in findings]
        if not {finding.code for finding in findings} & LAYOUT_CODES:
            rows[dataset.id] = read
    return found + list(reference_findings(wanted, rows))


# ---------------------------------------------------------------------------
# Command line.

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("files", nargs="*", type=Path, metavar="FILE",
                        help="input files to validate against --dataset")
    parser.add_argument("--dataset", metavar="DS-NN", help="the dataset the files belong to")
    parser.add_argument("--folder", type=Path, metavar="DIR",
                        help="a folder with the .csv file of every dataset, validated as a set")
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    if bool(args.files) != bool(args.dataset):
        parser.error("--dataset and at least one FILE go together")
    if args.folder is not None and args.files:
        parser.error("--folder does not go with --dataset")
    datasets, problems = load(args.root.resolve())
    findings = problems + eba_problems(args.root, datasets)
    by_id = {dataset.id: dataset for dataset in datasets}
    if args.files and not problems:
        dataset = by_id.get(args.dataset)
        if dataset is None or not dataset.validated:
            findings.append(f"{args.dataset}: is not a delimited-file dataset of "
                            f"{CONTRACT.as_posix()}")
        else:
            for path in args.files:
                try:
                    data = path.read_bytes()
                except OSError as error:
                    findings.append(f"{path}: cannot be read ({error.strerror})")
                    continue
                findings += [f"{path}: {finding}" for finding in validate_bytes(data, dataset)]
    count = len(args.files)
    if args.folder is not None and not problems:
        paths = sorted(args.folder.glob("*.csv"))
        count = len(paths)
        findings += [f"{args.folder / name}: {finding}" for name, finding in
                     validate_set({path.name: path.read_bytes() for path in paths}, datasets)]
    for finding in findings:
        print(f"FAIL: {finding}")
    status = "FAIL" if findings else "PASS"
    print(f"data-contract: {status} ({len(datasets)} dataset(s), {count} file(s) "
          "validated)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
