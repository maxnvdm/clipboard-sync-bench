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
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

# Keep these in step with results/README.md.
CSV_HEADER = ["test", "platform", "run", "value", "unit", "metric", "notes"]
PLATFORMS = {"linux", "windows", "android", "server"}
UNITS = {"MiB", "ms", "s", "bytes", "percent", "count"}
RUN_FILES = {"environment.md", "measurements.csv", "notes.md"}
RUN_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)+")

IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
EMBEDDED_IMAGE = re.compile(rb"data:image/[\w.+-]+[;,]")
FAKE_ADDRESSES = "tests/test_check.py"

# An opening fence can follow list and quote markers.
FENCE_OPEN = re.compile(r"((?:\s|>|[-*+]\s|\d+[.)]\s)*)(`{3,}(?=[^`]*$)|~{3,}).*")
FENCE_CLOSE = re.compile(r"\s*(`{3,}|~{3,})\s*")
CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
DEFINITION = re.compile(r" {0,3}\[(?!\^)([^\[\]]+)\]:\s*(\S+)")
FULL_REFERENCE = re.compile(r"\]\[(?!\^)([^\[\]]+)\]")
BRACKETS = re.compile(r"\[([^\[\]]+)\]")
INLINE = re.compile(r"\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[\"'(][^)]*)?\)")
GITHUB_FILE = re.compile(r"https://github\.com/[^/]+/[^/]+/(?:blob|tree)/([^/?#]+)")
COMMIT = re.compile(r"[0-9a-f]{40}")

# These flag anything that might be private, so expect an occasional false alarm. The
# lookahead finds overlapping matches.
IPV4 = re.compile(r"(?<!\d)(?=(\d{1,3}(?:\.\d{1,3}){3})(?!\d))")
VERSION = re.compile(r"(?<![A-Za-z0-9])[vV]$")
IPV6 = re.compile(r"[0-9a-fA-F]*:[0-9a-fA-F]*:[0-9a-fA-F:]*")
MAC = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5}(?![0-9a-fA-F])")
TAILNET = re.compile(r"[\w.-]+\.ts\.net\b", re.IGNORECASE)
# Git can build an email address from the computer's own name.
LOCAL_EMAIL = re.compile(
    r"@([^.]*|.*\.(local|localdomain|localnet|lan|home|internal|intranet|private|corp|router|gateway"
    r"|arpa|fritz\.box|speedport\.ip|ts\.net|\(none\)))$",
    re.IGNORECASE,
)
EMAIL_IN_TEXT = re.compile(r"<([^<>\s]+@[^<>\s]+)>")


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
PRIVATE_IPV6 = networks("fc00::/7", "fe80::/10") + SOLICITED_NODE


def within(address, ranges):
    return any(address.version == n.version and address in n for n in ranges)


def git(root, *args, **kwargs):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, **kwargs).stdout


def git_names(root, *args, **kwargs):
    # Git writes names as UTF-8 on every system, whatever the local code page.
    out = git(root, *args, **kwargs).decode("utf-8", "surrogateescape")
    return sorted({name for name in out.split("\0") if name})


# --- Private data ---


def read_ipv6(text):
    try:
        return ipaddress.IPv6Address(text)
    except ValueError:
        return None


def is_private_ipv6(line, match, strict):
    """Judge a run of hex digits and colons, which can include a label, a time or a port."""
    token = match.group()
    if match.start() and line[match.start() - 1].isalnum() and token[0] != ":":
        token = token.split(":", 1)[1]  # The end of a word, such as the "de" in "node:".
    if line[match.end():match.end() + 1].isalnum():
        token = token.rsplit(":", 1)[0]
    whole = read_ipv6(token) or read_ipv6(token[:-1]) or read_ipv6(token[1:])
    if whole is not None:
        rest = line[match.end():]
        if names_a_device(whole, rest, strict):
            return True
        if is_harmless(whole, rest):
            return False
    # Otherwise look for an address inside it.
    groups = token.split(":")
    for start in range(len(groups)):
        for end in range(start + 3, min(start + 9, len(groups)) + 1):
            part = read_ipv6(":".join(groups[start:end]))
            if part is None:
                continue
            if within(part, PRIVATE_IPV6) or (strict and whole is None and names_a_device(part, "", True)):
                return True
    return False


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


def is_harmless(address, rest):
    """True for addresses that are the same for everyone."""
    return (
        address.is_loopback
        or address.is_unspecified
        or within(address, EXAMPLES)
        or str(address) == "255.255.255.255"
        or (address.is_multicast and not within(address, SOLICITED_NODE))
        or is_shared_range(address, rest)
    )


def names_a_device(address, rest, strict):
    if is_harmless(address, rest):
        return False
    return strict or address.is_private or address.is_multicast or within(address, CGNAT)


def find_private(line, strict):
    """Return (start, end, kind) for each address or device name in a line, without overlaps."""
    found = [(*m.span(), "MAC address") for m in MAC.finditer(line)]
    found += [(*m.span(), "Tailscale name") for m in TAILNET.finditer(line)]
    for match in IPV4.finditer(line):
        start, end = match.span(1)
        if VERSION.search(line[:start]):
            continue
        try:
            address = ipaddress.IPv4Address(match[1])
        except ValueError:
            continue
        if names_a_device(address, line[end:], strict):
            found.append((start, end, "IPv4 address"))
    found += [(*m.span(), "IPv6 address") for m in IPV6.finditer(line) if is_private_ipv6(line, m, strict)]
    merged = []
    for start, end, kind in sorted(found):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]), merged[-1][2])
        else:
            merged.append((start, end, kind))
    return merged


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
    fence, quotes, opened = None, 0, 0
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            inside = re.match(r"(?:\s*>){%d}" % quotes, line)
            if inside:
                closing = FENCE_CLOSE.fullmatch(line[inside.end():])
                if closing and closing[1].startswith(fence):
                    fence = None
                continue
            fence = None  # The quote ended, which also ends a code block inside it.
        opening = FENCE_OPEN.fullmatch(line)
        if opening:
            fence, quotes, opened = opening[2], opening[1].count(">"), number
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


def blocked(root, names):
    """Return the names .gitignore blocks, in any letter case.

    An empty repo is used because Git refuses to judge an old path whose folder has changed.
    """
    if not names:
        return set()
    present = git_names(root, "ls-files", "-z", "-c", "-o", "--exclude-standard")
    rules = [n for n in present if n.split("/")[-1] == ".gitignore" and (root / n).is_file()]
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    with tempfile.TemporaryDirectory() as empty:
        git(empty, "init", "-q", env=env)
        for name in rules:
            copy = Path(empty) / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes((root / name).read_bytes())
        result = subprocess.run(
            ["git", "-C", empty, "-c", "core.ignoreCase=true", "-c", "core.excludesFile=",
             "check-ignore", "--no-index", "--stdin", "-z"],
            input="\0".join(names).encode("utf-8", "surrogateescape"), capture_output=True, env=env,
        )
    if result.returncode not in (0, 1):  # 1 means that nothing is blocked.
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))
    return set(result.stdout.decode("utf-8", "surrogateescape").split("\0")) - {""}


def read_blob(root, spec):
    """Return the contents of a file in a commit or the index, or None if it is not there."""
    result = subprocess.run(["git", "-C", str(root), "cat-file", "blob", spec], capture_output=True)
    return None if result.returncode else result.stdout


def has_image(name, data):
    """True for a file with a picture in it, which only a person can check."""
    return Path(name).suffix.lower() in IMAGES | {".svg"} or bool(EMBEDDED_IMAGE.search(data))


def check_files(root):
    """Return (files, problems, files with images)."""
    tracked = git_names(root, "ls-files", "-z", "-c")
    names = sorted({*tracked, *git_names(root, "ls-files", "-z", "-o", "--exclude-standard")})
    problems = [f"{name}: {BLOCKED}" for name in sorted(blocked(root, names))]
    files = [name for name in names if (root / name).is_file()]
    problems += check_run_folders(files)
    images = set()
    for name in files:
        data = (root / name).read_bytes()
        if has_image(name, data):
            images.add(name)
        text, found = check_contents(name, data)
        problems += found
        if text is not None and name.lower().endswith(".md"):
            problems += check_markdown(root, name, text)
        if text is not None and name.startswith("results/") and name.endswith("/measurements.csv"):
            problems += check_measurements(name, text)
    # Git commits the staged version, which can differ from the file on disk.
    for name in git_names(root, "diff", "--name-only", "-z"):
        data = read_blob(root, f":{name}")
        if data is not None:
            problems += [f"staged version of {p}" for p in check_contents(name, data)[1]]
            if has_image(name, data):
                images.add(name)
    return files, problems, images


def check_people(names, emails):
    """Check the names and email addresses that Git publishes with a commit."""
    problems = check_private("author", "\n".join([*names, *emails]))
    if not problems and any(LOCAL_EMAIL.search(email) for email in emails):
        problems = ["author: the email address contains a computer name."]
    return [
        f"{p} Set a public or noreply address with 'git config user.email', then redo the commit."
        for p in problems
    ]


def check_message(text):
    """Check a commit message, including emails in lines such as Signed-off-by."""
    problems = check_private("message", text)
    for number, line in enumerate(text.splitlines(), 1):
        if not find_private(line, False) and any(LOCAL_EMAIL.search(e) for e in EMAIL_IN_TEXT.findall(line)):
            problems.append(f"message:{number}: an email address contains a computer name. Reword the commit message.")
    return problems


def check_history(root, since):
    """Look for private data in every commit after `since`: deleting it later does not unpublish it.

    Return (commits, files with images, problems).
    """
    commits = git(root, "rev-list", "--reverse", f"{since}..HEAD", "--").decode().split()
    changed = {
        # -c lists only what a merge itself changed, not everything it brought in.
        commit: git_names(root, "diff-tree", "-r", "-c", "-z", "--root", "--no-commit-id", "--name-only", commit)
        for commit in commits
    }
    seen = sorted({name for names in changed.values() for name in names})
    ignored = blocked(root, seen)
    problems, images = [], set()
    for commit, names in changed.items():
        where = f"commit {commit[:9]}: "
        message = git(root, "log", "-1", "--format=%B", commit).decode("utf-8", "replace")
        people = git(root, "log", "-1", "--no-mailmap", "--format=%an%x00%cn%x00%ae%x00%ce", commit)
        people = people.decode("utf-8", "replace").strip("\n").split("\0")
        problems += [where + p for p in check_message(message)]
        problems += [where + p for p in check_people(people[:2], people[2:])]
        for name in names:
            data = read_blob(root, f"{commit}:{name}")
            if data is None:
                continue  # Deleted in this commit.
            if name in ignored:
                problems.append(f"{where}{name}: {BLOCKED}")
            if has_image(name, data):
                images.add(name)
            problems += [where + p for p in check_contents(name, data)[1]]
    return commits, images, problems


def main():
    parser = argparse.ArgumentParser(description="Check the docs and results in this repo.")
    parser.add_argument("--since", metavar="COMMIT", help="also check every commit after this one")
    since = parser.parse_args().since
    root = Path(__file__).resolve().parent.parent
    sys.stdout.reconfigure(errors="backslashreplace")

    files, problems, images = check_files(root)
    summary = f"Checked {len(files)} files"
    if since:
        try:
            commits, old_images, found = check_history(root, since)
        except subprocess.CalledProcessError as error:
            print(error.stderr.decode("utf-8", "replace").strip())
            print(f"Could not read the commits since '{since}'. Run 'git fetch origin' and try again.")
            return 2
        problems += found
        images |= old_images
        summary += f" and {len(commits)} commit(s)"
        if found:
            problems.append(
                "To fix a commit, rewrite the branch so that no commit contains the data. "
                "A new commit that deletes it is not enough."
            )
    for problem in problems:
        print(redact(problem))
    if images:
        print(redact(f"Pictures are not checked, so look at these files yourself: {', '.join(sorted(images))}"))
    print(f"{summary}: {'problems found' if problems else 'no problems'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
