#!/usr/bin/env python3
"""Check the docs and results in this repo. Needs only Python 3.9+ and git.

    python3 scripts/check.py                      check the files as they are now
    python3 scripts/check.py --since origin/main  also check every commit since then

Exits 1 and prints one line per problem, each saying how to fix it. Private values
are hidden in the output, because CI logs are public. It does not fetch links or
judge whether a claim is true. See REVIEW.md for that.
"""

import argparse
import csv
import io
import ipaddress
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

# Keep these in step with results/README.md.
CSV_HEADER = ["test", "platform", "run", "value", "unit", "metric", "notes"]
PLATFORMS = {"linux", "windows", "android", "server"}
UNITS = {"MiB", "ms", "s", "bytes", "percent", "count"}
RUN_FILES = {"environment.md", "measurements.csv", "notes.md"}
RUN_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)+")

IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
FAKE_ADDRESSES = "tests/test_check.py"

FENCE = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})(.*)")
CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
DEFINITION = re.compile(r" {0,3}\[(?!\^)([^\[\]]+)\]:\s*(\S+)")
FULL_REFERENCE = re.compile(r"\]\[(?!\^)([^\[\]]+)\]")
BRACKETS = re.compile(r"\[([^\[\]]+)\]")
INLINE = re.compile(r"\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[\"'(][^)]*)?\)")
GITHUB_FILE = re.compile(r"https://github\.com/[^/]+/[^/]+/(?:blob|tree)/([^/]+)")
COMMIT = re.compile(r"[0-9a-f]{40}")

# A leading "v" marks a version number, not an address. tcpdump writes address.port,
# so a fifth number does not make it a version.
IPV4 = re.compile(r"(?<![\d.vV])\d{1,3}(?:\.\d{1,3}){3}(?!\d)")
IPV6 = re.compile(r"[0-9a-fA-F]*:[0-9a-fA-F]*:[0-9a-fA-F:]*")
MAC = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5}(?![0-9a-fA-F])")
TAILNET = re.compile(r"[\w.-]+\.ts\.net\b", re.IGNORECASE)


def networks(*names):
    return [ipaddress.ip_network(name) for name in names]


CGNAT = networks("100.64.0.0/10")
EXAMPLES = networks("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")
# Ranges that are the same for everyone, so naming one identifies nobody.
SHARED_RANGES = networks(
    "0.0.0.0/0", "::/0", "2000::/3", "fc00::/7", "fd00::/8", "fe80::/10", "fd7a:115c:a1e0::/48"
)
# These multicast addresses contain part of a device's own address.
SOLICITED_NODE = networks("ff02::1:ff00:0/104")


def within(address, ranges):
    return any(address.version == n.version and address in n for n in ranges)


def git(root, *args, **kwargs):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, **kwargs).stdout


def git_names(root, *args, **kwargs):
    # Git writes names as UTF-8 on every system, whatever the local code page.
    out = git(root, *args, **kwargs).decode("utf-8", "surrogateescape")
    return sorted({name for name in out.split("\0") if name})


# --- Private data ---


def parse_ipv6(line, match):
    """Return the address in a run of hex digits and colons, or None."""
    token = match.group()
    if match.start() and line[match.start() - 1].isalnum() and token[0] != ":":
        token = token.split(":", 1)[1]  # The end of a label, such as the "de" in "node:".
    if line[match.end():match.end() + 1].isalnum():
        token = token.rsplit(":", 1)[0]
    groups = token.split(":")
    for text in (token, token[:-1], token[1:], token[1:-1], ":".join(groups[:8]), ":".join(groups[-8:])):
        try:
            return ipaddress.IPv6Address(text)
        except ValueError:
            continue
    return None


def is_shared_range(address, rest):
    """True for a range such as 100.64.0.0/10. A public prefix can identify a household."""
    size = re.match(r"/(\d{1,3})(?!\d)", rest)
    try:
        network = ipaddress.ip_network(f"{address}/{size.group(1)}")
    except (AttributeError, ValueError):
        return False
    if network.num_addresses == 1:
        return False
    if network.version == 4 and (network.is_private or within(address, CGNAT)):
        return True
    return network in SHARED_RANGES + SOLICITED_NODE


def names_a_device(address, rest, strict):
    if address.is_loopback or address.is_unspecified or within(address, EXAMPLES):
        return False
    if str(address) == "255.255.255.255":
        return False
    if address.is_multicast and not within(address, SOLICITED_NODE):
        return False
    if is_shared_range(address, rest):
        return False
    return strict or address.is_private or address.is_multicast or within(address, CGNAT)


def find_private(line, strict):
    """Return (start, end, kind) for each address or device name in a line."""
    found = [(*m.span(), "MAC address") for m in MAC.finditer(line)]
    found += [(*m.span(), "Tailscale name") for m in TAILNET.finditer(line)]
    for match in IPV4.finditer(line):
        try:
            address = ipaddress.IPv4Address(match.group())
        except ValueError:
            continue
        if names_a_device(address, line[match.end():], strict):
            found.append((*match.span(), "IPv4 address"))
    for match in IPV6.finditer(line):
        address = parse_ipv6(line, match)
        if address is not None and names_a_device(address, line[match.end():], strict):
            found.append((*match.span(), "IPv6 address"))
    return sorted(found)


def redact(text):
    """Hide private values, so that a public CI log does not repeat them."""
    for start, end, _ in reversed(find_private(text, strict=True)):
        text = text[:start] + "<hidden>" + text[end:]
    return text


def check_private(name, text):
    """Results are stricter than other files: public addresses count too."""
    strict = name.startswith("results/")
    advice = "Use a label such as <phone>, or write a version number as v1.2.3.4."
    problems = [f"{name}: the file name contains a {kind}. {advice}"
                for _, _, kind in find_private(name, strict)]
    for number, line in enumerate(text.splitlines(), 1):
        for start, _, kind in find_private(line, strict):
            problems.append(f"{name}:{number}: possible {kind} at column {start + 1}. {advice}")
    return problems


# --- Markdown ---


def prose_lines(text):
    """Yield (line number, line) outside fenced code. An unclosed fence yields its line and None."""
    fence, opened = None, 0
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.fullmatch(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = None
        elif match:
            fence, opened = match[1], number
        else:
            yield number, line
    if fence:
        yield opened, None


def count_cells(line):
    """GitHub splits cells on every pipe that is not escaped, even inside backticks."""
    line = line.strip()[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return len(re.findall(r"(?<!\\)\|", line)) + 1


def normal(label):
    return " ".join(label.lower().split())


def missing_file(root, name, target):
    """Return the path a local link points to if it does not exist, or None."""
    target = target.strip("<>")
    if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:|//", target):
        return None
    path = unquote(re.split(r"[#?]", target)[0])
    if not path:
        return None
    base = root if path.startswith("/") else (root / name).parent
    return None if (base / path.lstrip("/")).exists() else path


def check_markdown(root, name, text):
    problems = []
    defined, used, mentioned = {}, {}, set()
    width = None
    for number, line in prose_lines(text):
        where = f"{name}:{number}"
        if line is None:
            problems.append(f"{where}: this code block is never closed, so the rest was not checked. Close it.")
            break

        if line.lstrip().startswith("|"):
            cells = count_cells(line)
            if width is None:
                width = cells
            elif cells != width:
                problems.append(
                    f"{where}: table row has {cells} cells but its header has {width}. "
                    "Add or remove a cell, and write a literal | as \\|, even inside backticks."
                )
        else:
            width = None

        plain = CODE.sub("", line)
        targets = INLINE.findall(plain)
        definition = DEFINITION.match(line)
        if definition:
            label, target = normal(definition[1]), definition[2].strip("<>")
            targets = [target]
            if label in defined:
                problems.append(
                    f"{where}: [{label}] is already defined on line {defined[label]}. Rename or remove one."
                )
            defined.setdefault(label, number)
            ref = GITHUB_FILE.match(target)
            if ref and not COMMIT.fullmatch(ref[1]):
                problems.append(
                    f"{where}: [{label}] links to '{ref[1]}', which can change. "
                    "Use the full commit hash of the version checked."
                )
        else:
            for label in FULL_REFERENCE.findall(plain):
                used.setdefault(normal(label), number)
            mentioned.update(normal(label) for label in BRACKETS.findall(plain))

        for target in targets:
            path = missing_file(root, name, target)
            if path:
                problems.append(
                    f"{where}: link to '{path}', which does not exist. Fix the path. "
                    "It is relative to this file, or to the repo if it starts with /."
                )

    for label in sorted(used.keys() - defined.keys()):
        problems.append(
            f"{name}:{used[label]}: [{label}] has no definition. "
            f"Add '[{label}]: <url>' with the other sources."
        )
    for label in sorted(defined.keys() - mentioned):
        problems.append(f"{name}:{defined[label]}: [{label}] is never used. Cite it or delete the definition.")
    return problems


# --- Results ---


def check_measurements(name, text):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    rows = []
    try:
        for row in reader:
            if row:
                rows.append((reader.line_num, row))
    except csv.Error as error:
        return [f"{name}:{reader.line_num}: cannot read this as CSV ({error}). Look for a missing quote."]
    if not rows or rows[0][1] != CSV_HEADER:
        return [f"{name}:1: the header must be exactly '{','.join(CSV_HEADER)}'."]
    problems = []
    for number, row in rows[1:]:
        where = f"{name}:{number}"
        if any("\n" in cell or "\r" in cell for cell in row):
            problems.append(
                f"{where}: a cell runs over more than one line, which can hide rows. "
                "Look for a missing quote, and keep each note on one line."
            )
            continue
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
            problems.append(f"{where}: platform '{platform}' must be one of {', '.join(sorted(PLATFORMS))}.")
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
            problems.append(f"results/{run}: name the folder <YYYY-MM-DD>-<tool>-<label>, in lower case.")
        for missing in sorted(RUN_FILES - contents):
            problems.append(f"results/{run}: {missing} is missing. Copy it from results/_template.")
    return problems


# --- The repo ---

BLOCKED = (
    ".gitignore blocks this type of file because it can hold private data. Remove it from every "
    "commit in this branch, not only the latest, and publish a summary. If it was already pushed, "
    "treat it as public."
)


def read(name, data):
    """Return (text, problems). Text is None when the file cannot be checked."""
    try:
        text = data.decode("utf-8-sig")
        if "\0" not in text:
            return text, []
    except UnicodeDecodeError:
        pass
    if name.startswith("results/"):
        return None, [f"{name}: not UTF-8 text, so it cannot be checked. Save it as UTF-8, or describe it in notes.md."]
    if Path(name).suffix.lower() in IMAGES:
        return None, []
    return None, [f"{name}: not UTF-8 text, so it cannot be checked. Save it as UTF-8."]


def check_contents(name, data):
    """The checks that apply to old commits as well as current files."""
    text, problems = read(name, data)
    if name == FAKE_ADDRESSES:
        return text, problems
    return text, problems + check_private(name, text or "")


def check_files(root):
    problems = [f"{name}: {BLOCKED}" for name in git_names(root, "ls-files", "-z", "-c", "-i", "--exclude-standard")]
    files = [
        name for name in git_names(root, "ls-files", "-z", "-c", "-o", "--exclude-standard")
        if (root / name).is_file()
    ]
    problems += check_run_folders(files)
    for name in files:
        text, found = check_contents(name, (root / name).read_bytes())
        problems += found
        if text is not None and name.lower().endswith(".md"):
            problems += check_markdown(root, name, text)
        if text is not None and name.startswith("results/") and name.endswith("/measurements.csv"):
            problems += check_measurements(name, text)
    return files, problems


def check_history(root, since):
    """Look for private data in every commit after `since`: deleting it later does not unpublish it."""
    commits = git(root, "rev-list", "--reverse", f"{since}..HEAD", "--").decode().split()
    problems = []
    for commit in commits:
        where = f"commit {commit[:9]}: "
        message = git(root, "log", "-1", "--format=%B", commit).decode("utf-8", "replace")
        problems += [where + p for p in check_private("message", message)]
        # -c lists only what a merge itself changed, not everything it brought in.
        names = git_names(root, "diff-tree", "-r", "-c", "-z", "--root", "--no-commit-id", "--name-only", commit)
        for name in names:
            blob = subprocess.run(
                ["git", "-C", str(root), "cat-file", "blob", f"{commit}:{name}"], capture_output=True
            )
            if blob.returncode:
                continue  # Deleted in this commit.
            ignored = subprocess.run(
                ["git", "-C", str(root), "check-ignore", "-q", "--no-index", "--", name]
            ).returncode == 0
            if ignored:
                problems.append(f"{where}{name}: {BLOCKED}")
            problems += [where + p for p in check_contents(name, blob.stdout)[1]]
    return commits, problems


def main():
    parser = argparse.ArgumentParser(description="Check the docs and results in this repo.")
    parser.add_argument("--since", metavar="COMMIT", help="also check every commit after this one")
    since = parser.parse_args().since
    root = Path(__file__).resolve().parent.parent
    sys.stdout.reconfigure(errors="backslashreplace")

    files, problems = check_files(root)
    summary = f"Checked {len(files)} files"
    if since:
        try:
            commits, found = check_history(root, since)
        except subprocess.CalledProcessError as error:
            print(error.stderr.decode("utf-8", "replace").strip())
            print(f"Could not read the commits since '{since}'. Run 'git fetch origin' and try again.")
            return 2
        problems += found
        summary += f" and {len(commits)} commit(s)"
        if found:
            problems.append(
                "To fix a commit, rewrite the branch so that no commit contains the data. "
                "A new commit that deletes it is not enough."
            )
    for problem in problems:
        print(redact(problem))
    print(f"{summary}: {'problems found' if problems else 'no problems'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
