"""Each test breaks one rule and checks that scripts/check.py reports it.

Every address here is made up.
"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check  # noqa: E402

HEADER = ",".join(check.CSV_HEADER)
SHA = "a" * 40
TABLE = "| a | b |\n|---|---|\n"


class Markdown(unittest.TestCase):
    def run_on(self, text, root="/nonexistent"):
        return check.check_markdown(Path(root), "a.md", text)

    def assert_one(self, text, expected):
        problems = self.run_on(text)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(expected, problems[0])

    def test_clean(self):
        text = TABLE + f"| [x][s] | `p\\|q` \\| r |\n\n[s]: https://github.com/o/r/blob/{SHA}/f\n"
        self.assertEqual(self.run_on(text), [])

    def test_table_rows(self):
        self.assert_one(TABLE + "| 1 |\n", "a.md:3: table row has 1 cells")
        self.assert_one(TABLE + "| `p|q` | r |\n", "has 3 cells")
        self.assertEqual(self.run_on(TABLE + "| 1 ||\n|| 2 |\n"), [])

    def test_undefined_reference(self):
        self.assert_one("[x][nope]\n", "no definition")

    def test_unused_definition(self):
        self.assert_one("[s]: https://example.com\n", "never used")

    def test_short_references_and_footnotes_count_as_used(self):
        for use in ("[s]", "[s][]", "[S]", "![s]"):
            with self.subTest(use=use):
                self.assertEqual(self.run_on(f"{use}\n\n[s]: https://example.com\n"), [])
        self.assertEqual(self.run_on("x[^1]\n\n[^1]: note here\n"), [])

    def test_duplicate_definition(self):
        self.assert_one("[x][s]\n\n[s]: https://a.example\n[s]: https://b.example\n", "already defined")

    def test_unpinned_source(self):
        self.assert_one("[x][s]\n\n[s]: https://github.com/o/r/blob/main/f\n", "can change")
        self.assert_one("[x][s]\n\n[s]: https://github.com/o/r/tree/main#usage\n", "can change")
        for end in ("", "/f", "#usage", "?tab=readme#usage"):
            with self.subTest(end=end):
                self.assertEqual(self.run_on(f"[x][s]\n\n[s]: https://github.com/o/r/tree/{SHA}{end}\n"), [])

    def test_local_links(self):
        self.assert_one("[x](gone.md#part)\n", "does not exist")
        self.assert_one('[x](gone.md "title")\n', "does not exist")
        self.assert_one("[x][s]\n\n[s]: gone.md\n", "does not exist")
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a b.md").write_text("ok")
            for target in ("a%20b.md", "/a%20b.md#part", "<a b.md>", "#part", "https://example.com/x"):
                with self.subTest(target=target):
                    self.assertEqual(self.run_on(f"[x]({target})\n", folder), [])

    def test_code_is_ignored(self):
        for text in ("```\n[x][nope]\n```\n", "`[y][nope]`\n", "``a ` [y][nope]``\n",
                     "````\n```\n[x][nope]\n````\n", "~~~\n```\n[x][nope]\n~~~\n",
                     "```\n> ```\n[x][nope]\n```\n", "> ```\n> > ```\n> [x][nope]\n> ```\n"):
            with self.subTest(text=text):
                self.assertEqual(self.run_on(text), [])

    def test_text_after_code_is_checked(self):
        for code in ("```inline``` text", "````\n```\n````", "~~~\n```\n~~~", "```py\n```", "1. ```sh\n   a\n   ```", "- ~~~\n  a\n  ~~~", "> ```\n> a\n> ```",
                     "> ```\n> a\n", "> > ```\n> > a\n> b", "- > ```\n  > a\n  > ```"):
            with self.subTest(code=code):
                self.assert_one(f"{code}\n[x][nope]\n", "no definition")

    def test_quote_at_the_end_closes_its_code_block(self):
        self.assertEqual(self.run_on("> ```\n> a\n"), [])

    def test_unclosed_code_block(self):
        self.assert_one("text\n```\n[x][nope]\n", "a.md:2: this code block is never closed")


class Measurements(unittest.TestCase):
    def run_on(self, *rows):
        return check.check_measurements("results/r/measurements.csv", "\n".join([HEADER, *rows]) + "\n")

    def test_clean(self):
        self.assertEqual(self.run_on('memory_idle,linux,1,81.5,MiB,pss,"direct, LAN"', "", ""), [])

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

    def test_missing_quote_does_not_hide_rows(self):
        good = "memory_idle,linux,1,1,MiB,pss,"
        self.assertIn("missing quote", self.run_on(good + '"oops', "bad,bad,x,x,x,x,")[0])
        self.assertIn("more than one line", self.run_on(good + '"oops', good + 'x"')[0])

    def test_gate_only_run_may_be_empty(self):
        self.assertEqual(self.run_on(), [])

    def test_wrong_header(self):
        self.assertIn("header", check.check_measurements("m.csv", "a,b\n")[0])


class Private(unittest.TestCase):
    def count(self, text, name="results/r/notes.md"):
        return len(check.check_private(name, text))

    def test_found_everywhere(self):
        for value in ("192.168.1.20", "10.0.0.5", "100.101.102.103", "192.168.1.20/24",
                      "fd7a:115c:a1e0::1", "fe80::1%wlan0", "fd12:3456:789a::/48",
                      "aa:bb:cc:dd:ee:ff", "AA-BB-CC-DD-EE-FF", "my-phone.tail1234.ts.net"):
            for text in (value, f"sent to {value}.", f"peer:{value}", f"MAC:{value}", f"node:{value}",
                         f"{value}: timed out", f"[{value}]:443", f"wlan_{value}", f"addr.{value}",
                         f"...{value}", f"recv {value}", f"Added:{value}", f"12:30:45:{value}",
                         f"notes.md:12:{value}", f"dead:{value}"):
                with self.subTest(text=text):
                    self.assertGreaterEqual(self.count(text, "notes.md"), 1)

    def test_tcpdump(self):
        self.assertEqual(self.count("IP 192.168.1.20.53124 > 100.101.102.103.443: Flags"), 2)
        self.assertEqual(self.count("IP6 fe80::1.5353 > ff02::fb.5353: 0"), 1)
        self.assertEqual(self.count("ff02::1:ff12:3456"), 1)

    def test_joined_to_other_numbers(self):
        for text in ("recv192.168.1.20", "1.192.168.1.20", "fe80::1:51820", "2a02:8010::1:51820"):
            with self.subTest(text=text):
                self.assertEqual(self.count(text), 1)

    def test_public_only_in_results(self):
        for value in ("8.8.8.8:443", "2a02:8010:1234:5600::/64", "203.0.114.8/29", "2a02:8010::1"):
            with self.subTest(value=value):
                self.assertEqual(self.count(value, "METHOD.md"), 0)
                self.assertEqual(self.count(value), 1)

    def test_not_private(self):
        for value in ("3.0.0.3190", "v1.2.3.4", "10.0.22631.4", "127.0.0.1", "::1", "0.0.0.0:80",
                      "192.0.2.7", "100.64.0.0/10", "192.168.0.0/16", "fe80::/10", "224.0.0.251",
                      "239.255.255.250:1900", "ff02::fb", "255.255.255.255", "12:30:45",
                      "2027-01-05T12:30:45", "std::fs::read", SHA):
            with self.subTest(value=value):
                self.assertEqual(self.count(value), 0)

    def test_file_names(self):
        self.assertEqual(self.count("", "results/r/192.168.1.20-my-phone.tail1.ts.net.md"), 1)
        self.assertEqual(self.count("", "results/r/screenshot.192.168.1.20.md"), 1)

    def test_output_hides_values(self):
        for value in ("192.168.1.20", "8.8.8.8", "fd7a:115c:a1e0::1", "aa:bb:cc:dd:ee:ff", "a.tail1.ts.net"):
            with self.subTest(value=value):
                self.assertNotIn(value, check.check_private("results/r/notes.md", value)[0])
                self.assertNotIn(value, check.redact(f"results/r/{value}.md: problem"))


class Repo(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # Git sets GIT_DIR and others for hooks. They would point these tests at the real repo.
        clean = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env = mock.patch.dict(os.environ, clean, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.root = Path(folder.name)
        self.git("init", "-q")
        self.write(".gitignore", "*.pcap\n")
        self.base = self.commit("base")

    def git(self, *args, email="t@example.com"):
        return check.git(self.root, "-c", "user.name=t", "-c", f"user.email={email}",
                         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args).decode().strip()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def commit(self, message, **kwargs):
        self.git("add", "-f", "-A")
        self.git("commit", "-q", "-m", message, **kwargs)
        return self.git("rev-parse", "HEAD")

    def files(self):
        return "\n".join(check.check_files(self.root)[1])

    def history(self):
        return "\n".join(check.check_history(self.root, self.base)[2])

    def test_folders(self):
        good = [f"results/2027-01-05-copyq-linux-laptop-a/{f}" for f in check.RUN_FILES]
        self.assertEqual(check.check_run_folders(["results/README.md", *good]), [])
        self.assertEqual(len(check.check_run_folders(["results/MyRun/notes.md"])), 3)

    def test_blocked_file_stays_a_problem_after_it_is_deleted(self):
        self.write("trace.pcap", "x")
        self.commit("add")
        self.assertIn("trace.pcap: .gitignore blocks", self.files())
        self.git("rm", "-q", "trace.pcap")
        self.commit("remove")
        self.assertEqual(self.files(), "")
        self.assertIn("trace.pcap: .gitignore blocks", self.history())

    def test_address_stays_a_problem_after_it_is_deleted(self):
        self.write("notes.md", "192.168.1.20\n")
        self.commit("add")
        self.write("notes.md", "<phone>\n")
        self.commit("seen on 10.0.0.5")
        self.assertEqual(self.files(), "")
        self.assertIn("notes.md:1: possible IPv4", self.history())
        self.assertIn("message:1: possible IPv4", self.history())

    def test_blocked_names_in_any_case(self):
        shutil.copy(Path(check.__file__).parent.parent / ".gitignore", self.root)
        names = ["APP.LOG", "app.log.1", "logs/x.log.gz", "trace.pcap1", "clip.db-wal", ".env.local",
                 "app.log-20270105", "syslog.1", "syslog-20270105", "clip.db.bak", "clip.db3", "clip.sqlite.bak", "cap.har.gz", "x.cap.gz"]
        for name in names:
            self.write(name, "x")
        self.commit("add")
        for text in (self.files(), self.history()):
            for name in names:
                self.assertIn(f"{name}: .gitignore blocks", text)

    def test_blocked_file_in_a_folder_that_became_a_link(self):
        self.write("d/x.pcap", "x")
        self.commit("add")
        shutil.rmtree(self.root / "d")
        try:
            os.symlink(self.root / "elsewhere", self.root / "d")
        except OSError:
            self.skipTest("needs permission to create links")
        self.commit("replace")
        self.assertIn("d/x.pcap: .gitignore blocks", self.history())

    def test_computer_name_in_author_email(self):
        for number, email in enumerate(("u@laptop", "u@laptop.local", "u@laptop.(none)", "u@laptop.tail1.ts.net",
                                        "u@laptop.fritz.box", "u@laptop.localnet")):
            with self.subTest(email=email):
                self.write("n.md", str(number))
                base = self.git("rev-parse", "HEAD")
                self.commit("add", email=email)
                problems = check.check_history(self.root, base)[2]
                self.assertTrue(problems)
                self.assertIn("git config user.email", problems[0])

    def test_handle_in_git_name(self):
        self.write("n.md", "x")
        self.git("add", "n.md")
        self.git("-c", "user.name=Max @handle", "commit", "-q", "-m", "thanks @someone and <t@example.com>")
        self.assertIn("@handle", self.git("log", "-1", "--format=%an"))
        self.assertEqual(self.history(), "")

    def test_computer_name_in_sign_off(self):
        self.write("n.md", "x")
        self.commit("add\n\nSigned-off-by: t <t@laptop.local>")
        self.assertIn("message:3: an email address contains a computer name", self.history())

    def test_gitignore_in_a_subfolder(self):
        self.write("sub/.gitignore", "!*.pcap\n")
        self.write("sub/t.pcap", "x")
        self.commit("add")
        for text in (self.files(), self.history()):
            self.assertIn("sub/t.pcap: .gitignore blocks", text)
            self.assertIn("sub/.gitignore: only the main .gitignore counts", text)
        self.git("rm", "-q", "-r", "sub")
        self.commit("remove")
        self.assertEqual(self.files(), "")
        self.assertIn("sub/t.pcap: .gitignore blocks", self.history())

    def test_files_with_pictures_are_listed(self):
        self.write("a.svg", "<svg/>")
        self.write("b.md", "![x](data:image" + "/png;base64,AAAA)")
        self.write("c.md", "no picture")
        self.commit("add")
        self.git("rm", "-q", "b.md")
        self.commit("remove")
        self.assertEqual(check.check_files(self.root)[2], {"a.svg"})
        self.assertEqual(check.check_history(self.root, self.base)[1], {"a.svg", "b.md"})

    def test_staged_version(self):
        self.write("n.md", "192.168.1.9\n")
        self.git("add", "n.md")
        self.write("n.md", "<phone>\n")
        self.assertIn("staged version of n.md:1: possible IPv4", self.files())

    def test_git_hook_variables_do_not_reach_the_tests(self):
        self.assertFalse([key for key in os.environ if key.startswith("GIT_")])

    def test_clean_history(self):
        self.write("notes.md", "fine\n")
        self.commit("add")
        self.assertEqual(self.history(), "")

    def test_files_that_are_not_utf8(self):
        self.write("a.txt", "192.168.1.20".encode("utf-16"))
        self.write("b.txt", "192.168.1.20".encode("utf-16-le"))
        self.write("c.md", "é".encode("latin-1"))
        self.write("logo.png", b"\xff\xfe\x00")
        self.write("results/shot.png", b"\xff\xfe\x00")
        text = self.files()
        for name in ("a.txt", "b.txt", "c.md", "results/shot.png"):
            self.assertIn(f"{name}: not UTF-8", text)
        self.assertNotIn("logo.png", text)

    def test_csv_from_excel(self):
        run = "results/2027-01-05-copyq-lab-a"
        self.write(f"{run}/environment.md", "x\n")
        self.write(f"{run}/notes.md", "x\n")
        row = "memory_idle,linux,1,81.5,MiB,pss,"
        self.write(f"{run}/measurements.csv", f"{HEADER}\r\n{row}\r\n\r\n".encode("utf-8-sig"))
        self.assertEqual(self.files(), "")

    def test_file_names_do_not_depend_on_the_code_page(self):
        self.write("café.md", "192.168.1.20\n")
        with mock.patch("locale.getpreferredencoding", return_value="cp1252"):
            self.assertIn("café.md:1: possible IPv4", self.files())

    def test_main_hides_values_and_fails(self):
        self.write("scripts/check.py", "")
        self.write("192.168.1.20.md", "10.0.0.5\n")
        self.write("logo.png", b"\xff\xfe\x00")
        out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(check, "__file__", str(self.root / "scripts/check.py")), \
                mock.patch.object(sys, "argv", ["check.py", "--since", self.base]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(check.main(), 1)
        out.seek(0)
        text = out.read()
        self.assertIn("<hidden>.md:1: possible IPv4", text)
        self.assertIn("look at these files yourself: logo.png", text)
        self.assertNotIn("192.168", text)
        self.assertNotIn("10.0.0.5", text)


if __name__ == "__main__":
    unittest.main()
