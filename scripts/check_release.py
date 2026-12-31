"""Validate an evidence register, not the product or the truth of its evidence."""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

COLUMNS = "id stage required version environment expected actual status evidence sha256".split()
TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "checks.csv"
STATUSES = {"PASS", "FAIL", "BLOCKED", "SKIP", "NOT_RUN"}
ON_TARGET = {"isolation", "target", "recovery", "cutover"}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != COLUMNS:
            raise ValueError("invalid CSV header")
        entries = {}
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"line {line}: invalid columns")
            r = {k: v.strip() for k, v in row.items()}
            key = r["id"]
            if not key or key in entries:
                raise ValueError(f"line {line}: missing or duplicate ID")
            if r["required"] not in ("yes", "release", "no"):
                raise ValueError(f"{key}: invalid requirement")
            if not r["stage"] or not r["expected"] or r["status"] not in STATUSES:
                raise ValueError(f"{key}: missing stage, expectation or valid status")
            entries[key] = r
    if not entries:
        raise ValueError("empty register")
    return entries


def evidence_issue(row, register):
    rel = Path(row["evidence"])
    root = register.parent
    file = (root / rel).resolve()
    if (rel.anchor or root not in file.parents or file == register or
            not file.is_file() or not file.stat().st_size):
        return "invalid evidence file"
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for part in iter(lambda: stream.read(1048576), b""):
            digest.update(part)
    if digest.hexdigest() != row["sha256"].lower():
        return "SHA256 mismatch"
    return None


def check(path, version, target, profile="release"):
    if not version.strip() or not target.strip() or profile not in ("release", "pilot"):
        raise ValueError("provide version, target and a valid profile")
    if profile == "release" and re.search(r"(^|[^a-z])test([^a-z]|$)|试测|测试版", version, re.I):
        raise ValueError("a TEST artifact cannot serve as a release candidate")
    baseline = read_rows(TEMPLATE)
    entries = read_rows(path)
    problems = []
    required = passed = 0
    for key, rule in baseline.items():
        row = entries.get(key)
        if not row:
            if profile == "release" or rule["required"] == "yes":
                problems.append(f"{key}: missing baseline case")
            continue
        if row["stage"] != rule["stage"] or row["required"] not in ("yes", rule["required"]):
            problems.append(f"{key}: changed stage or weakened requirement")
    for key, row in entries.items():
        must = row["required"] == "yes" or (profile == "release" and row["required"] == "release")
        if must:
            required += 1
            if row["status"] != "PASS":
                problems.append(f"{key}: {row['status']}")
        elif row["status"] == "NOT_RUN":
            continue
        if row["version"] != version:
            problems.append(f"{key}: wrong version")
        if not row["actual"] or not row["environment"]:
            problems.append(f"{key}: missing result or environment")
        if row["stage"] in ON_TARGET and row["environment"] != target:
            problems.append(f"{key}: wrong target")
        if row["status"] == "PASS":
            issue = evidence_issue(row, path.resolve())
            if issue:
                problems.append(f"{key}: {issue}")
            elif must:
                passed += 1
        elif not must:
            print(f"Review non-required case {key}: {row['status']}")
    print(f"{profile}: {len(entries)} rows, {passed}/{required} required rows with PASS and matching evidence, "
          f"{len(problems)} problems")
    for message in problems:
        print(message)
    return int(bool(problems))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--profile", choices=("pilot", "release"), default="release")
    args = parser.parse_args()
    try:
        sys.exit(check(args.csv, args.version, args.target, args.profile))
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
