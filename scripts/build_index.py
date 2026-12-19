#!/usr/bin/env python3
"""Generate dynamic course sections in README.md and CATALOG.md from courses/*/course.json.

Each course branch only edits files inside courses/<slug>/ (including course.json),
so parallel course PRs never collide on root README.md or CATALOG.md.
"""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import sys
import urllib.parse
from dataclasses import dataclass

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
COURSES_DIR = REPO_ROOT / "courses"
README_PATH = REPO_ROOT / "README.md"
CATALOG_PATH = REPO_ROOT / "CATALOG.md"

TRACKS: dict[str, dict[str, str]] = {
    "A": {
        "name": "Systems, OS & Embedded Engineering",
        "icon": "🖥️",
        "color": "0969DA",
        "empty": "Courses will be added here as OS & embedded projects are documented.",
    },
    "B": {
        "name": "Networking, Telephony & Distributed Systems",
        "icon": "📡",
        "color": "8250DF",
        "empty": "Courses will be added here as networking & distributed systems projects are documented.",
    },
    "C": {
        "name": "Software Architecture, Web & Security Engineering",
        "icon": "🛡️",
        "color": "1A7F37",
        "empty": "Courses will be added here as software & security projects are documented.",
    },
    "D": {
        "name": "Hardware, Electronics & Cyber-Physical Systems",
        "icon": "⚡",
        "color": "BF8700",
        "empty": "Courses will be added here as hardware & PCB projects are documented.",
    },
    "E": {
        "name": "AI, Machine Learning & Agentic Systems",
        "icon": "🤖",
        "color": "CF222E",
        "empty": "Courses will be added here as AI & ML projects are documented.",
    },
}

STATUS_COLORS: dict[str, str] = {
    "Active": "1A7F37",
    "Complete": "0969DA",
    "Draft": "BF8700",
}

REQUIRED_FIELDS = ("title", "tagline", "track", "icon", "status", "level", "prerequisites")


@dataclass
class Course:
    slug: str
    title: str
    tagline: str
    track: str
    icon: str
    status: str
    level: str
    prerequisites: str
    tags: list[str]
    modules: int
    labs: int
    case_studies: int
    has_reference: bool
    has_capstone: bool


def shield_url(label: str, message: str, color: str, style: str = "flat-square") -> str:
    enc_label = urllib.parse.quote(label.replace("-", "--").replace("_", "__"), safe="")
    enc_msg = urllib.parse.quote(message.replace("-", "--").replace("_", "__"), safe="")
    return f"https://img.shields.io/badge/{enc_label}-{enc_msg}-{color}?style={style}"


def status_badge_html(status: str) -> str:
    color = STATUS_COLORS.get(status, "57606A")
    url = shield_url("Status", status, color)
    return f'<img src="{url}" alt="Status: {html.escape(status)}" />'


def status_badge_md(status: str) -> str:
    color = STATUS_COLORS.get(status, "57606A")
    url = shield_url("Status", status, color)
    return f"![{status}]({url})"


def count_subdirs(path: pathlib.Path) -> int:
    if not path.is_dir():
        return 0
    return sum(1 for p in path.iterdir() if p.is_dir() and not p.name.startswith("."))


def count_case_studies(path: pathlib.Path) -> int:
    if not path.is_dir():
        return 0
    return sum(
        1
        for p in path.iterdir()
        if p.is_file() and p.suffix == ".md" and p.name.lower() != "readme.md"
    )


def load_courses() -> tuple[list[Course], list[str]]:
    courses: list[Course] = []
    errors: list[str] = []

    if not COURSES_DIR.is_dir():
        return [], [f"Missing courses directory: {COURSES_DIR}"]

    for course_dir in sorted(p for p in COURSES_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
        slug = course_dir.name
        meta_path = course_dir / "course.json"
        if not meta_path.is_file():
            errors.append(f"courses/{slug}/course.json is missing")
            continue

        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"courses/{slug}/course.json is invalid JSON: {exc}")
            continue

        if not isinstance(data, dict):
            errors.append(f"courses/{slug}/course.json must be a JSON object")
            continue

        missing = [f for f in REQUIRED_FIELDS if not isinstance(data.get(f), str) or not data[f].strip()]
        if missing:
            errors.append(f"courses/{slug}/course.json missing/empty required fields: {', '.join(missing)}")
            continue

        track = data["track"].strip().upper()
        if track not in TRACKS:
            errors.append(f"courses/{slug}/course.json has invalid track '{track}' (expected one of {', '.join(TRACKS)})")
            continue

        status = data["status"].strip()
        if status not in STATUS_COLORS:
            errors.append(f"courses/{slug}/course.json has invalid status '{status}' (expected one of {', '.join(STATUS_COLORS)})")
            continue

        raw_tags = data.get("tags", [])
        if not isinstance(raw_tags, list) or not all(isinstance(t, str) and t.strip() for t in raw_tags):
            errors.append(f"courses/{slug}/course.json 'tags' must be a list of non-empty strings")
            continue

        has_reference = (course_dir / "reference" / "hardware-blueprint.md").is_file()
        has_capstone = (course_dir / "capstone" / "README.md").is_file()

        courses.append(
            Course(
                slug=slug,
                title=data["title"].strip(),
                tagline=data["tagline"].strip(),
                track=track,
                icon=data["icon"].strip(),
                status=status,
                level=data["level"].strip(),
                prerequisites=data["prerequisites"].strip(),
                tags=[t.strip() for t in raw_tags],
                modules=count_subdirs(course_dir / "modules"),
                labs=count_subdirs(course_dir / "labs"),
                case_studies=count_case_studies(course_dir / "case-studies"),
                has_reference=has_reference,
                has_capstone=has_capstone,
            )
        )

    courses.sort(key=lambda c: (c.track, c.slug))
    return courses, errors


def render_stats_badges(courses: list[Course]) -> str:
    total_courses = len(courses)
    total_modules = sum(c.modules for c in courses)
    total_labs = sum(c.labs for c in courses)
    total_cases = sum(c.case_studies for c in courses)
    active_tracks = len({c.track for c in courses})

    badges = [
        f'![Courses]({shield_url("Courses", str(total_courses), "0969DA", "for-the-badge")})',
        f'![Modules]({shield_url("Modules", str(total_modules), "1A7F37", "for-the-badge")})',
        f'![Hands-On Labs]({shield_url("Hands-On Labs", str(total_labs), "8250DF", "for-the-badge")})',
        f'![Case Studies]({shield_url("Case Studies", str(total_cases), "BF8700", "for-the-badge")})',
        f'![Active Tracks]({shield_url("Active Tracks", f"{active_tracks}/{len(TRACKS)}", "57606A", "for-the-badge")})',
    ]
    return "\n".join(badges)


def plural(n: int, singular: str, plural_form: str | None = None) -> str:
    word = singular if n == 1 else (plural_form or f"{singular}s")
    return f"{n} {word}"


def render_card_cell(course: Course) -> str:
    track_info = TRACKS[course.track]
    base = f"./courses/{course.slug}"
    links = [
        f'<a href="{base}/README.md">Syllabus</a>',
        f'<a href="{base}/setup/README.md">Setup</a>',
        f'<a href="{base}/case-studies/README.md">Case Studies</a>',
    ]
    if course.has_reference:
        links.append(f'<a href="{base}/reference/hardware-blueprint.md">Hardware Blueprint</a>')
    if course.has_capstone:
        links.append(f'<a href="{base}/capstone/README.md">Capstone</a>')

    stats_parts = [
        f"<strong>{course.modules}</strong> {'Module' if course.modules == 1 else 'Modules'}",
        f"<strong>{course.labs}</strong> {'Lab' if course.labs == 1 else 'Labs'}",
        f"<strong>{course.case_studies}</strong> {'Case Study' if course.case_studies == 1 else 'Case Studies'}",
    ]
    tags_html = " ".join(f"<code>{html.escape(t)}</code>" for t in course.tags[:5])

    lines = [
        '    <td width="50%" valign="top">',
        f'      <h3>{html.escape(course.icon)} <a href="{base}/README.md">{html.escape(course.title)}</a></h3>',
        f'      <p>{status_badge_html(course.status)} <sub>Track {course.track} · {html.escape(track_info["name"])}</sub></p>',
        f'      <p>{html.escape(course.tagline)}</p>',
        f'      <p>📚 {" · ".join(stats_parts)}</p>',
    ]
    if tags_html:
        lines.append(f"      <p>{tags_html}</p>")
    lines.append(f'      <p><sub>{" · ".join(links)}</sub></p>')
    lines.append("    </td>")
    return "\n".join(lines)


def render_cards_grid(courses: list[Course]) -> str:
    if not courses:
        return "_No courses registered yet._"

    rows: list[str] = ["<table>"]
    for i in range(0, len(courses), 2):
        pair = courses[i : i + 2]
        rows.append("  <tr>")
        for course in pair:
            rows.append(render_card_cell(course))
        if len(pair) == 1:
            rows.append('    <td width="50%" valign="top"><sub><em>More courses coming soon — see <a href="./CATALOG.md">CATALOG.md</a> for all 5 tracks.</em></sub></td>')
        rows.append("  </tr>")
    rows.append("</table>")
    return "\n".join(rows)


def render_compact_table(courses: list[Course]) -> str:
    if not courses:
        return "_No courses registered yet._"

    lines = [
        "| Track | Course | Content | Status |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for c in courses:
        track_info = TRACKS[c.track]
        base = f"./courses/{c.slug}"
        content = f"{plural(c.modules, 'Module')} · {plural(c.labs, 'Lab')} · {plural(c.case_studies, 'Case')}"
        if c.has_reference:
            content += " · Blueprint"
        lines.append(
            f"| {track_info['icon']} **Track {c.track}** | {c.icon} [**{c.title}**]({base}/README.md)<br><sub>{c.tagline}</sub> | {content} | {status_badge_md(c.status)} |"
        )
    return "\n".join(lines)


def render_readme_courses(courses: list[Course], style: str) -> str:
    if style == "cards":
        return render_cards_grid(courses)
    if style == "compact":
        return render_compact_table(courses)
    # "both": show 2-column visual cards directly + collapsible compact table right below
    return "\n".join(
        [
            render_cards_grid(courses),
            "",
            "<details>",
            "<summary><strong>📋 Compact Table View</strong> (click to expand)</summary>",
            "",
            render_compact_table(courses),
            "",
            "</details>",
        ]
    )


def render_catalog_tracks(courses: list[Course]) -> str:
    by_track: dict[str, list[Course]] = {k: [] for k in TRACKS}
    for c in courses:
        by_track[c.track].append(c)

    sections: list[str] = []
    for key, info in TRACKS.items():
        sections.append(f"### {info['icon']} Track {key} — {info['name']}")
        sections.append("| Course | Content | Level | Prerequisites | Status |")
        sections.append("| :--- | :--- | :--- | :--- | :--- |")
        track_courses = by_track[key]
        if not track_courses:
            sections.append(f"| *{info['empty']}* | — | — | — | — |")
        else:
            for c in track_courses:
                base = f"./courses/{c.slug}"
                content = f"{c.modules}M · {c.labs}L · {c.case_studies}CS"
                if c.has_reference:
                    content += " · Ref"
                sections.append(
                    f"| {c.icon} [{c.title}]({base}/README.md)<br><sub>`courses/{c.slug}`</sub> | {content} | {c.level} | {c.prerequisites} | {status_badge_md(c.status)} |"
                )
        sections.append("")
    return "\n".join(sections).rstrip()


def replace_block(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    if start_marker not in text or end_marker not in text:
        raise ValueError(f"Markers {start_marker} / {end_marker} not found")
    before, rest = text.split(start_marker, 1)
    _, after = rest.split(end_marker, 1)
    return f"{before}{start_marker}\n{replacement}\n{end_marker}{after}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build README.md and CATALOG.md course indexes from courses/*/course.json.")
    parser.add_argument(
        "--readme-style",
        choices=("cards", "compact", "both"),
        default="both",
        help="Layout for the README.md course showcase (default: both).",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate courses/*/course.json files without modifying README.md or CATALOG.md.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if README.md or CATALOG.md is out of date.",
    )
    args = parser.parse_args()

    courses, errors = load_courses()
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"Validated {len(courses)} course(s) from courses/*/course.json.")
    if args.validate_only:
        return 0

    readme_orig = README_PATH.read_text(encoding="utf-8")
    readme_new = replace_block(readme_orig, "<!-- STATS:START -->", "<!-- STATS:END -->", render_stats_badges(courses))
    readme_new = replace_block(
        readme_new,
        "<!-- COURSES:START -->",
        "<!-- COURSES:END -->",
        render_readme_courses(courses, args.readme_style),
    )

    catalog_orig = CATALOG_PATH.read_text(encoding="utf-8")
    catalog_new = replace_block(
        catalog_orig,
        "<!-- CATALOG:START -->",
        "<!-- CATALOG:END -->",
        render_catalog_tracks(courses),
    )

    changed = (readme_new != readme_orig) or (catalog_new != catalog_orig)
    if args.check:
        if changed:
            print("ERROR: README.md or CATALOG.md is out of date. Run: python3 scripts/build_index.py", file=sys.stderr)
            return 1
        print("README.md and CATALOG.md are up to date.")
        return 0

    if readme_new != readme_orig:
        README_PATH.write_text(readme_new, encoding="utf-8")
        print("Updated README.md")
    if catalog_new != catalog_orig:
        CATALOG_PATH.write_text(catalog_new, encoding="utf-8")
        print("Updated CATALOG.md")
    if not changed:
        print("No changes needed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
