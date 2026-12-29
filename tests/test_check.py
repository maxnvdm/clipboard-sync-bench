"""Each test breaks one rule and checks that scripts/check.py reports it."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check  # noqa: E402

HEADER = ",".join(check.CSV_HEADER)
SHA = "a" * 40


class Markdown(unittest.TestCase):
    def run_on(self, text):
        return check.check_markdown(Path("/nonexistent"), "a.md", text)

    def assert_one(self, text, expected):
        problems = self.run_on(text)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(expected, problems[0])

    def test_clean(self):
        text = f"| a | b |\n|---|---|\n| [x][s] | `p|q` \\| r |\n\n[s]: https://github.com/o/r/blob/{SHA}/f\n"
        self.assertEqual(self.run_on(text), [])

    def test_uneven_table(self):
        self.assert_one("| a | b |\n|---|---|\n| 1 |\n", "a.md:3: table row has 1 cells")

    def test_undefined_reference(self):
        self.assert_one("[x][nope]\n", "no definition")

    def test_unused_definition(self):
        self.assert_one("[s]: https://example.com\n", "never used")

    def test_duplicate_definition(self):
        self.assert_one("[x][s]\n\n[s]: https://a.example\n[s]: https://b.example\n", "already defined")

    def test_unpinned_source(self):
        self.assert_one("[x][s]\n\n[s]: https://github.com/o/r/blob/main/f\n", "can change")

    def test_missing_file(self):
        self.assert_one("[x](gone.md#part)\n", "does not exist")

    def test_code_is_ignored(self):
        self.assertEqual(self.run_on("```\n[x][nope]\n```\n`[y][nope]`\n"), [])


class Measurements(unittest.TestCase):
    def run_on(self, *rows):
        return check.check_measurements("results/r/measurements.csv", "\n".join([HEADER, *rows]) + "\n")

    def test_clean(self):
        self.assertEqual(self.run_on('memory_idle,linux,1,81.5,MiB,pss,"direct, LAN"'), [])

    def test_bad_values(self):
        for row, expected in {
            "Memory Idle,linux,1,1,MiB,pss,": "snake_case",
            "memory_idle,macos,1,1,MiB,pss,": "platform",
            "memory_idle,linux,0,1,MiB,pss,": "whole number",
            "memory_idle,linux,1,81 MiB,MiB,pss,": "plain number",
            "memory_idle,linux,1,nan,MiB,pss,": "plain number",
            "memory_idle,linux,1,1,MB,pss,": "unit",
            "memory_idle,linux,1,1,MiB,pss,a,b": "8 columns",
        }.items():
            with self.subTest(row=row):
                problems = self.run_on(row)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(expected, problems[0])

    def test_gate_only_run_may_be_empty(self):
        self.assertEqual(self.run_on(), [])

    def test_wrong_header(self):
        self.assertIn("header", check.check_measurements("m.csv", "a,b\n")[0])


class Private(unittest.TestCase):
    def test_found_everywhere(self):
        for value in ("192.168.1.20", "10.0.0.5", "100.101.102.103", "fd7a:115c:a1e0::1",
                      "192.168.1.20/24", "aa:bb:cc:dd:ee:ff", "my-phone.tail1234.ts.net"):
            with self.subTest(value=value):
                self.assertEqual(len(check.check_private("notes.md", f"sent to {value}.")), 1)

    def test_public_address_only_in_results(self):
        self.assertEqual(check.check_private("METHOD.md", "8.8.8.8"), [])
        self.assertEqual(len(check.check_private("results/r/notes.md", "8.8.8.8:443")), 1)

    def test_not_addresses(self):
        for value in ("3.0.0.3190", "v1.2.3.4", "127.0.0.1", "192.0.2.7", "100.64.0.0/10", "12:30:45", "10.0.22631.4"):
            with self.subTest(value=value):
                self.assertEqual(check.check_private("results/r/notes.md", value), [])


class Repo(unittest.TestCase):
    def test_folders(self):
        good = [f"results/2027-01-05-copyq-linux-laptop-a/{f}" for f in check.RUN_FILES]
        self.assertEqual(check.check_run_folders(["results/README.md", *good]), [])
        self.assertEqual(len(check.check_run_folders(["results/MyRun/notes.md"])), 3)

    def test_blocked_and_binary_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", folder], check=True)
            (root / ".gitignore").write_text("*.pcap\n")
            (root / "trace.pcap").write_text("x")
            (root / "results").mkdir()
            (root / "results/shot.png").write_bytes(b"\xff\xfe\x00")
            subprocess.run(["git", "-C", folder, "add", "-f", "."], check=True)
            text = "\n".join(check.check_repo(root)[1])
            self.assertIn("trace.pcap: .gitignore blocks", text)
            self.assertIn("results/shot.png: not a text file", text)


if __name__ == "__main__":
    unittest.main()
