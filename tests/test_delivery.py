"""Offline regression examples. No accounts, network or real attachments."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def archive(files):
    data = io.BytesIO()
    with ZipFile(data, "w") as package:
        for name, content in files.items():
            package.writestr(name, content)
    return data.getvalue()


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def run_check(self, script, *args, expected=0, message=""):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "scripts" / script), *map(str, args)],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=20,
        )
        details = result.stdout + result.stderr
        self.assertEqual(result.returncode, expected, details)
        self.assertIn(message, details)

    def table(self, name):
        with (ROOT / "assets" / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def write_table(self, name, rows):
        with (self.work / name).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_score_examples(self):
        rows = self.table("scores.csv")
        # Fixed synthetic responses exercise the checker, not an application.
        values = ["18.00", "20", "20", "-3", "17.99", "0", "40"]
        self.assertEqual(len(rows), len(values))
        for row, value in zip(rows, values):
            row["actual"] = value
        self.write_table("scores.csv", rows)
        self.run_check("check_scores.py", "scores.csv", message="7 score cases, 0 problems")
        for wrong, reason in [("17", "expected 18"), ("", "invalid score"),
                              ("NaN", "invalid score"), ("18.001", "invalid score")]:
            with self.subTest(wrong=wrong):
                rows[0]["actual"] = wrong
                self.write_table("scores.csv", rows)
                self.run_check("check_scores.py", "scores.csv", expected=1, message=reason)

    def register(self, pilot=False):
        rows = self.table("checks.csv")
        proof = self.work / "synthetic.txt"
        proof.write_bytes(b"demo fixture only")
        digest = hashlib.sha256(proof.read_bytes()).hexdigest()
        for row in rows:
            if pilot and row["required"] == "release":
                continue
            row.update(version="demo", environment="lab", status="PASS",
                       actual="dummy", evidence=proof.name, sha256=digest)
        return rows

    def validate(self, rows, profile="release", version="demo", problem=""):
        self.write_table("checks.csv", rows)
        self.run_check("check_release.py", "checks.csv", "--target", "lab",
                       "--profile", profile, "--version", version,
                       expected=int(bool(problem)), message=problem)

    def test_profiles(self):
        self.validate(self.register(True), "pilot")
        self.validate(self.register())
        self.validate(self.register(True), problem="T02: NOT_RUN")
        self.validate(self.register(), version="demo-TEST", problem="TEST artifact")

    def test_missing_or_weakened_case(self):
        rows = self.register()
        self.validate([r for r in rows if r["id"] != "F02"], problem="missing baseline")
        rows[0]["required"] = "no"
        self.validate(rows, problem="weakened requirement")

    def test_invalid_evidence(self):
        for field, value, reason in [
            ("evidence", "../outside.txt", "invalid evidence"),
            ("sha256", "0" * 64, "SHA256 mismatch"),
            ("environment", "wrong", "wrong target"),
            ("status", "BLOCKED", "T01: BLOCKED"),
            ("version", "old", "wrong version"),
            ("id", "T02", "duplicate ID"),
        ]:
            with self.subTest(field=field):
                rows = self.register()
                next(r for r in rows if r["id"] == "T01")[field] = value
                self.validate(rows, problem=reason)

    def test_two_attachments(self):
        # Minimal header stubs test structural checks only, not file rendering.
        png, pdf = b"\x89PNG-test", b"%PDF-test"
        data = dict(term="demo-term", batch="B1", students=2, appNo="A1",
                    studentNo="S1", score="3.50", materialIds=["M1", "M2"])
        for name, body in {"result.json": json.dumps(data).encode(),
                           "screen.png": png, "proof.pdf": pdf}.items():
            (self.work / name).write_bytes(body)
        materials = [dict(materialNo=mid, sha256=hashlib.sha256(content).hexdigest())
                     for mid, content in zip(data["materialIds"], (png, pdf))]
        item = dict(appNo="A1", studentId="S1", finalValue="3.50", materials=materials)
        packages, scope = {}, []
        for student in ("S1", "S2"):
            manifest = dict(formal=True, term="demo-term", batchId="B1",
                            student=dict(userId=student, studentNo=student),
                            items=[item] if student == "S1" else [])
            contents = {"版本清单.json": json.dumps(manifest), "填报说明.pdf": pdf,
                        "填报明细.xlsx": archive({"xl/workbook.xml": b"<workbook/>"})}
            if student == "S1":
                contents.update({"demo/原件/M1.png": png, "demo/原件/M2.pdf": pdf,
                                 "demo/上传图片/M1.png": png, "demo/上传图片/M2-page-1.png": png})
            name = student + ".zip"
            packages[name] = archive(contents)
            scope.append(dict(file=name, job=dict(status="SUCCEEDED", student_id=student, batch_id="B1")))
        packages["scope-manifest.json"] = json.dumps(scope)
        (self.work / "all.zip").write_bytes(archive(packages))
        (self.work / "one.zip").write_bytes(packages["S1.zip"])
        args = ("result.json", "one.zip", "all.zip", "screen.png", "proof.pdf")
        self.run_check("check_college_zip.py", *args, message="PASS: roster 2")
        (self.work / "screen.png").write_bytes(png + b"changed")
        self.run_check("check_college_zip.py", *args, expected=1, message="original mismatch")


if __name__ == "__main__":
    unittest.main()
