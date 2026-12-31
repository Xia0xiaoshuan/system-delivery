"""Compare measured section scores with independent decimal examples. Read only."""
import argparse
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

COLUMNS = "id base additions deductions cap expected actual".split()
TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "scores.csv"


def number(value):
    # Accept ordinary decimal scores only. No rounding or missing-to-zero coercion.
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?", value.strip()):
        raise ValueError("missing or invalid score (use at most two decimal places)")
    return Decimal(value.strip())


def read_cases(path, measured):
    cases = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != COLUMNS:
            raise ValueError("invalid score header")
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"line {line}: invalid columns")
            key = row["id"].strip()
            if not key or key in cases:
                raise ValueError(f"line {line}: missing or duplicate ID")
            try:
                inputs = tuple(number(row[k]) for k in COLUMNS[1:6])
                actual = number(row["actual"]) if measured else None
            except ValueError as error:
                raise ValueError(f"{key}: {error}") from error
            base, additions, deductions, cap, expected = inputs
            if min(inputs[:4]) < 0:
                raise ValueError(f"{key}: negative input, deductions must be positive or zero")
            if min(base + additions - deductions, cap) != expected:
                raise ValueError(f"{key}: manual expectation disagrees with net formula")
            cases[key] = (inputs, actual)
    if not cases:
        raise ValueError("empty score register")
    return cases


def check(path):
    required = read_cases(TEMPLATE, False)
    observed = read_cases(path, True)
    problems = []
    for key, (inputs, _) in required.items():
        if key not in observed or observed[key][0] != inputs:
            problems.append(f"{key}: missing or changed baseline case")
    for key, (inputs, actual) in observed.items():
        if actual != inputs[-1]:
            problems.append(f"{key}: expected {inputs[-1]}, observed {actual}")
    print(f"{len(observed)} score cases, {len(problems)} problems")
    for problem in problems:
        print(problem)
    return int(bool(problems))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    try:
        sys.exit(check(parser.parse_args().csv))
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
