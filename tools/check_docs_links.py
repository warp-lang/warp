#!/usr/bin/env python3
"""Fail when a link in this repository names a path that does not exist.

Scope: every tracked file under docs/, examples/ and tests/, and every tracked
markdown file anywhere in the repository.

Two kinds of reference are resolved against the checkout:

- a relative markdown link or image target, [text](path) or ![alt](path),
  resolved against the directory of the file that holds it;
- a URL of the form github.com/warp-lang/warp/(blob|tree)/main/<path>, whose
  <path> is read as a path in this repository.

Both are compared to the tracked paths exactly as spelled, so a reference that
differs only in case is broken here even when a case-insensitive filesystem
would open it.

Every other absolute link is fetched and a 404, or any other answer a retry
does not clear, fails the run.

A path that does not exist fails the run unless .github/docs-link-allowlist
holds a line for it naming the issue that will fix it. An allowlist line whose
path now exists, or that no reference names any more, fails too: the list only
shrinks.
"""

import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ALLOWLIST = ".github/docs-link-allowlist"
SCOPE_DIRS = ("docs/", "examples/", "tests/")
SELF_URL = re.compile(
    r"https?://(?:www\.)?github\.com/warp-lang/warp/(?:blob|tree)/main/"
    r"([^\s()\[\]{}<>\"'`,]+)"
)
ANY_URL = re.compile(r"https?://[^\s()\[\]{}<>\"'`]+")
MD_TARGET = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
ISSUE = re.compile(r"^(#\d+|[A-Z][A-Z0-9]*-\d+)$")

SKIP_SCHEMES = ("http://", "https://", "mailto:", "mailto;", "#")


def tracked_files():
    out = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, check=True
    ).stdout
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def exists(path, tracked):
    if path in ("", "."):
        return True
    prefix = path.rstrip("/") + "/"
    return path in tracked or any(p.startswith(prefix) for p in tracked)


def read_text(path):
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8", "replace")


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def strip_fragment(target):
    return target.split("#")[0].split("?")[0].rstrip("/")


def resolve(directory, target):
    if target.startswith("/"):
        joined = target.lstrip("/")
    else:
        joined = os.path.join(directory, target)
    resolved = os.path.normpath(joined).replace("\\", "/")
    return resolved


def fetch(url):
    """Return (ok, description). A 404 is final; 429, 5xx and network errors retry."""
    headers = {"User-Agent": "warp-docs-link-check"}
    description = "no attempt"
    for attempt in range(3):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status < 400, str(response.status)
        except urllib.error.HTTPError as error:
            description = str(error.code)
            if 400 <= error.code < 500 and error.code != 429:
                return False, description
        except Exception as error:  # network, timeout, TLS, DNS
            description = type(error).__name__ + ": " + str(error)
        time.sleep(2 * (attempt + 1))
    return False, description


def load_allowlist(problems):
    allow = {}
    if not os.path.exists(ALLOWLIST):
        return allow
    for number, raw in enumerate(read_text(ALLOWLIST).splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split(None, 2)
        if len(fields) != 3 or not ISSUE.match(fields[1]):
            problems.append(
                "%s:%d: entry is not `<path> <issue> <reason>`: %s"
                % (ALLOWLIST, number, line)
            )
            continue
        path, issue, reason = fields
        if path in allow:
            problems.append("%s:%d: %s is listed twice" % (ALLOWLIST, number, path))
            continue
        allow[path] = (issue, reason)
    return allow


def main():
    tracked = tracked_files()
    tracked_set = set(tracked)
    scope = [
        path
        for path in tracked
        if path.endswith(".md") or path.startswith(SCOPE_DIRS)
    ]

    missing = {}  # repository path -> first reference that names it
    urls = {}  # absolute URL -> first reference that names it
    relative_links = 0
    self_urls = 0

    for path in scope:
        text = read_text(path)
        directory = os.path.dirname(path)
        if path.endswith(".md"):
            for match in MD_TARGET.finditer(text):
                raw = match.group(1)
                if raw.startswith(SKIP_SCHEMES):
                    continue
                target = strip_fragment(raw)
                if not target:
                    continue
                relative_links += 1
                resolved = resolve(directory, target)
                if resolved.startswith("../") or not exists(resolved, tracked_set):
                    missing.setdefault(
                        resolved, "%s:%d: %s" % (path, line_of(text, match.start()), raw)
                    )
        for match in SELF_URL.finditer(text):
            self_urls += 1
            target = strip_fragment(match.group(1))
            if not exists(target, tracked_set):
                missing.setdefault(
                    target, "%s:%d: %s" % (path, line_of(text, match.start()), match.group(0))
                )
        for match in ANY_URL.finditer(text):
            raw = match.group(0)
            if SELF_URL.match(raw):
                continue
            urls.setdefault(raw, "%s:%d" % (path, line_of(text, match.start())))

    print(
        "docs links: %d files in scope, %d relative links, %d self-repository URLs, "
        "%d absolute URLs" % (len(scope), relative_links, self_urls, len(urls))
    )

    problems = []
    allow = load_allowlist(problems)

    for path in sorted(missing):
        if path not in allow:
            problems.append("broken: %s -> %s" % (missing[path], path))
    for path in sorted(allow):
        issue, reason = allow[path]
        if path not in missing:
            if exists(path, tracked_set):
                problems.append(
                    "stale: %s now exists, so its %s entry must go" % (path, issue)
                )
            else:
                problems.append(
                    "stale: %s is missing but no link names it, so its %s entry must go"
                    % (path, issue)
                )

    if allow:
        print("allowlisted: %d paths" % len(allow))
        for path in sorted(allow):
            issue, reason = allow[path]
            print("  %s  %s  %s" % (path, issue, reason))

    for url in sorted(urls):
        ok, description = fetch(url)
        print("%s %-6s %s" % ("ok  " if ok else "FAIL", description, url))
        if not ok:
            problems.append("unreachable: %s -> %s (%s)" % (urls[url], url, description))

    if problems:
        print("\ndocs links: %d problems" % len(problems))
        for problem in problems:
            print("  " + problem)
        return 1
    print("\ndocs links: every link resolves")
    return 0


if __name__ == "__main__":
    sys.exit(main())
