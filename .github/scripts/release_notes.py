"""Generate release notes from Conventional Commits reachable at a release tag."""

from __future__ import annotations

import re
import subprocess
import sys

SECTIONS = {
    "feat": "Features",
    "fix": "Fixes",
    "docs": "Documentation",
    "build": "Build and CI",
    "ci": "Build and CI",
}
CONVENTIONAL_COMMIT = re.compile(r"^([a-z]+)(?:\([^)]+\))?(!)?: ")


def release_notes(tag: str) -> str:
    """Group commits since the previous reachable release tag."""
    previous = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", f"{tag}^"],
        capture_output=True,
        text=True,
        check=False,
    )
    revision = f"{previous.stdout.strip()}..{tag}" if previous.returncode == 0 else tag
    commits = subprocess.check_output(
        ["git", "log", "--no-merges", "--format=%h %s", revision],
        text=True,
    )
    sections: dict[str, list[str]] = {
        name: []
        for name in ("Breaking changes", *dict.fromkeys(SECTIONS.values()), "Other changes")
    }
    for line in commits.splitlines():
        sha, subject = line.split(" ", 1)
        conventional = CONVENTIONAL_COMMIT.match(subject)
        section = "Other changes"
        if conventional:
            kind, breaking = conventional.groups()
            section = "Breaking changes" if breaking else SECTIONS.get(kind, section)
        sections[section].append(f"- {subject} ({sha})")

    version = tag.removeprefix("v")
    notes = [
        f"# playwright-utils-python {version}",
        "",
        f"Install with `pip install playwright-utils-python=={version}`.",
    ]
    for section, entries in sections.items():
        if entries:
            notes.extend(("", f"## {section}", "", *entries))
    return "\n".join(notes)


if __name__ == "__main__":
    print(release_notes(sys.argv[1]))
