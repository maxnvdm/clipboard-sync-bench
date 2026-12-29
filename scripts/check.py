#!/usr/bin/env python3
"""Check the docs and results in this repo. Needs only Python 3.9+ and git.

Run from anywhere: python3 scripts/check.py
Exits 1 and prints one line per problem, each saying how to fix it.
It does not fetch links or judge whether a claim is true. See REVIEW.md for that.
"""

import csv
import io
import ipaddress
import re
import subprocess
import sys
from pathlib import Path

# Keep these in step with results/README.md.
CSV_HEADER = ["test", "platform", "run", "value", "unit", "metric", "notes"]
PLATFORMS = {"linux", "windows", "android", "server"}
UNITS = {"MiB", "ms", "s", "bytes", "percent", "count"}
RUN_FILES = {"environment.md", "measurements.csv", "notes.md"}
RUN_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)+")

FENCE = re.compile(r"^\s*(```|~~~)")
CODE = re.compile(r"`[^`]*`")
DEFINITION = re.compile(r"^\[([^\]]+)\]:\s+(\S+)")
REFERENCE = re.compile(r"\]\[([^\]]+)\]")
INLINE = re.compile(r"\]\(([^)\s]+)\)")
GITHUB_FILE = re.compile(r"https://github\.com/[^/]+/[^/]+/(?:blob|tree)/([^/]+)")
COMMIT = re.compile(r"[0-9a-f]{40}")

# A leading "v" or a longer dotted number marks a version, not an address.
IPV4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w]|\.\d)")
IPV6 = re.compile(r"(?<![\w:])[0-9a-fA-F:]*:[0-9a-fA-F:]*:[0-9a-fA-F:]*(?![\w:])")
MAC = re.compile(r"(?<![\w:-])[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5}(?![\w:-])")
TAILNET = re.compile(r"[\w-]+\.ts\.net\b")
CGNAT = ipaddress.ip_network("100.64.0.0/10")
EXAMPLES = [
    ipaddress.ip_network(n)
    for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")
]


def git_files(root, *args):
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", *args],
        check=True, capture_output=True, text=True,
    ).stdout
    return sorted({name for name in out.split("\0") if name})


def prose_lines(text):
    """Yield (line number, line) outside fenced code blocks."""
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            yield number, line


def count_cells(line):
    line = CODE.sub(lambda m: m.group().replace("|", " "), line)
    return len(re.findall(r"(?<!\\)\|", line.strip().strip("|"))) + 1


def check_markdown(root, name, text):
    problems = []
    defined, used = {}, {}
    width = None
    for number, line in prose_lines(text):
        where = f"{name}:{number}"

        if line.lstrip().startswith("|"):
            cells = count_cells(line)
            if width is None:
                width = cells
            elif cells != width:
                problems.append(
                    f"{where}: table row has {cells} cells but its header has {width}. "
                    "Add or remove a cell, and write a literal | as \\|."
                )
        else:
            width = None

        definition = DEFINITION.match(line)
        if definition:
            label, target = definition.group(1).lower(), definition.group(2)
            if label in defined:
                problems.append(
                    f"{where}: [{label}] is already defined on line {defined[label]}. "
                    "Rename or remove one."
                )
            defined.setdefault(label, number)
            ref = GITHUB_FILE.match(target)
            if ref and not COMMIT.fullmatch(ref.group(1)):
                problems.append(
                    f"{where}: [{label}] links to '{ref.group(1)}', which can change. "
                    "Use the full commit hash of the version checked."
                )
            continue

        plain = CODE.sub("", line)
        for label in REFERENCE.findall(plain):
            used.setdefault(label.lower(), number)
        for target in INLINE.findall(plain):
            path = target.split("#")[0]
            if not path or re.match(r"[a-z][a-z0-9+.-]*:", path):
                continue
            if not (root / name).parent.joinpath(path).exists():
                problems.append(
                    f"{where}: link to '{path}', which does not exist. "
                    "Fix the path; it is relative to this file."
                )

    for label in sorted(used.keys() - defined.keys()):
        problems.append(
            f"{name}:{used[label]}: [{label}] has no definition. "
            f"Add '[{label}]: <url>' with the other sources."
        )
    for label in sorted(defined.keys() - used.keys()):
        problems.append(
            f"{name}:{defined[label]}: [{label}] is never used. "
            "Cite it or delete the definition."
        )
    return problems


def check_measurements(name, text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or rows[0] != CSV_HEADER:
        return [f"{name}:1: the header must be exactly '{','.join(CSV_HEADER)}'."]
    problems = []
    for number, row in enumerate(rows[1:], 2):
        where = f"{name}:{number}"
        if len(row) != len(CSV_HEADER):
            problems.append(
                f"{where}: {len(row)} columns, expected {len(CSV_HEADER)}. "
                "Put quotes around a note that contains a comma."
            )
            continue
        test, platform, run, value, unit, _, _ = row
        if not re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)*", test):
            problems.append(f"{where}: test '{test}' must be snake_case, such as memory_idle.")
        if platform not in PLATFORMS:
            problems.append(
                f"{where}: platform '{platform}' must be one of {', '.join(sorted(PLATFORMS))}."
            )
        if not re.fullmatch(r"[1-9][0-9]*", run):
            problems.append(f"{where}: run '{run}' must be a whole number from 1.")
        if not re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", value):
            problems.append(
                f"{where}: value '{value}' must be a plain number. "
                "Put the unit in 'unit' and anything else in 'notes'."
            )
        if unit not in UNITS:
            problems.append(f"{where}: unit '{unit}' must be one of {', '.join(sorted(UNITS))}.")
    return problems


def check_run_folders(files):
    problems, runs = [], {}
    for name in files:
        parts = name.split("/")
        if parts[0] == "results" and len(parts) > 2:
            runs.setdefault(parts[1], set()).add("/".join(parts[2:]))
    for run, contents in sorted(runs.items()):
        if run != "_template" and not RUN_NAME.fullmatch(run):
            problems.append(
                f"results/{run}: name the folder <YYYY-MM-DD>-<tool>-<label>, in lower case."
            )
        for missing in sorted(RUN_FILES - contents):
            problems.append(f"results/{run}: {missing} is missing. Copy it from results/_template.")
    return problems


def is_range(text):
    """True for a whole network such as 100.64.0.0/10, which names no device."""
    try:
        network = ipaddress.ip_network(re.match(r"[0-9a-fA-F:.]+/\d+", text).group())
    except (AttributeError, ValueError):
        return False
    return network.num_addresses > 1


def check_private(name, text):
    """Find addresses and device names. Results are stricter: public addresses count too."""
    problems = []
    strict = name.startswith("results/")
    for number, line in enumerate(text.splitlines(), 1):
        found = [m.group() for m in MAC.finditer(line)] + [m.group() for m in TAILNET.finditer(line)]
        for match in [*IPV4.finditer(line), *IPV6.finditer(line)]:
            try:
                address = ipaddress.ip_address(match.group())
            except ValueError:
                continue
            if is_range(line[match.start():]):
                continue
            if address.is_loopback or address.is_unspecified:
                continue
            if any(address.version == n.version and address in n for n in EXAMPLES):
                continue
            if strict or address.is_private or (address.version == 4 and address in CGNAT):
                found.append(match.group())
        for value in found:
            problems.append(
                f"{name}:{number}: '{value}' looks like a real address or device name. "
                "Replace it with a label such as <phone>, or write a version number as v1.2.3.4."
            )
    return problems


def check_repo(root):
    root = Path(root)
    problems = [
        f"{name}: .gitignore blocks this type of file because it can hold private data. "
        f"Run 'git rm --cached {name}' and publish a summary instead."
        for name in git_files(root, "-c", "-i", "--exclude-standard")
    ]
    files = [
        name for name in git_files(root, "-c", "-o", "--exclude-standard")
        if (root / name).is_file()
    ]
    problems += check_run_folders(files)
    for name in files:
        try:
            text = (root / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            if name.startswith("results/"):
                problems.append(f"{name}: not a text file. Describe it in notes.md instead.")
            continue
        if not name.startswith("tests/"):  # The tests need fake addresses.
            problems += check_private(name, text)
        if name.endswith(".md"):
            problems += check_markdown(root, name, text)
        if name.startswith("results/") and name.endswith("/measurements.csv"):
            problems += check_measurements(name, text)
    return files, problems


def main():
    files, problems = check_repo(Path(__file__).resolve().parent.parent)
    for problem in problems:
        print(problem)
    print(f"Checked {len(files)} files: {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
