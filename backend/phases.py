#!/usr/bin/env python3
"""
Phase Board - backend

For every git repo in ~/Shrinkhal-Github it works out:
  - which PHASE the project is in (from the files you already write)
  - whether that phase is done or still in progress
  - the NEXT STEP
  - when you last committed
and saves it all to ~/.phase-board/board.json for the desktop widget.

How it chooses the phase and next step:
  1. Use the highest-numbered phase document, including names such as
     PHASE_<N>.md and README-phase3.md. In a templated phase document,
     a filled "Prediction vs result" section marks the phase done.
  2. If there is no phase document, use the first unfinished phase in
     docs/PROGRESS.md, or the last listed phase if they are all complete.
  3. Apply "## Resume here" in HANDOFF.md last. It provides the resume
     text and overrides the next step when present, not the phase number.

Run it:
  python3 phases.py --print
Uses only the Python standard library.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time

ROOT = "~/Shrinkhal-Github"
OUT_FILE = "~/.phase-board/board.json"

# Your 3 upskilling projects: always shown, always on top (folder names)
FOCUS = {
    "ForgeLens": "flagship",
    "2026-hybrid-nodule-v2": "paper",
    "improving-kldet-tiny-object-detection": "edge CV",
}

SKIP_DIRS = {"node_modules", "venv", ".venv", "__pycache__", "data", "datasets", "logs", "media", "archive"}
NOT_A_PHASE = ("template", "decision", "number", "explainer", "narration", "voiceover")


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------

def read_text(path, limit=200_000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def clean(line, width=110):
    """Markdown line -> short plain text."""
    line = re.sub(r"<!--.*?-->", "", line)
    line = re.sub(r"[*_`#>]", "", line)
    line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)     # [text](link) -> text
    line = " ".join(line.split())
    if len(line) > width:
        line = line[: width - 1].rstrip() + "…"
    return line


def sections(text):
    """Split markdown into {"## heading": body} (level-2 headings only)."""
    found = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return {name: "\n".join(body) for name, body in found.items()}


def is_empty(body):
    """True if a section has nothing written in it yet
    (only comments, blank lines, or a table with just its header)."""
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    table = [l for l in lines if l.startswith("|")]
    other = [l for l in lines if not l.startswith("|")]
    return not other and len(table) <= 2


def run(cmd, cwd):
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ------------------------------------------------------------------
# Finding repos and phase files
# ------------------------------------------------------------------

def find_repos(root, depth=2):
    repos = []
    try:
        entries = sorted(os.scandir(root), key=lambda e: e.name.lower())
    except OSError:
        return repos
    for entry in entries:
        if not entry.is_dir(follow_symlinks=False) or entry.name.startswith("."):
            continue
        if os.path.exists(os.path.join(entry.path, ".git")):
            repos.append(entry.path)
        elif depth > 1 and entry.name not in SKIP_DIRS:
            repos.extend(find_repos(entry.path, depth - 1))
    return repos


PHASE_FILE = re.compile(r"phase[-_ ]?(\d+)[^/]*\.md$", re.IGNORECASE)


def phase_files(repo):
    """{phase number: path} for PHASE_7.md, phase-0.md, README-phase3.md ...
    Looks in the repo, docs/, and one more folder level."""
    found = {}
    for folder, dirs, files in os.walk(repo):
        level = folder[len(repo):].count(os.sep)
        dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in SKIP_DIRS and level < 2]
        for name in files:
            match = PHASE_FILE.search(name)
            if not match or any(word in name.lower() for word in NOT_A_PHASE):
                continue
            number = int(match.group(1))
            path = os.path.join(folder, name)
            # prefer the "PHASE_7.md" style over "phase-7.md" if both exist
            if number not in found or name.upper().startswith("PHASE_"):
                found[number] = path
    return found


# ------------------------------------------------------------------
# Reading each kind of file
# ------------------------------------------------------------------

def has_decisions_file(path, number):
    """True if PHASE_<N>_decisions.md sits next to the phase doc
    (then an empty "Decisions" section inside the doc is fine)."""
    folder = os.path.dirname(path)
    try:
        names = os.listdir(folder)
    except OSError:
        return False
    for name in names:
        lower = name.lower()
        if "decision" in lower and re.search(r"phase[-_ ]?" + str(number) + r"\D", lower):
            return True
    return False


def from_phase_doc(path, number):
    """PHASE_<N>.md written from your PHASE_TEMPLATE."""
    text = read_text(path)
    title = ""
    for line in text.splitlines():
        if line.startswith("# "):
            heading = clean(line, 80)
            match = re.match(r"phase\s*\d+\s*[:\-–]\s*(.+)", heading, re.IGNORECASE)
            title = match.group(1) if match else heading
            break

    parts = sections(text)
    result = parts.get("Prediction vs result")
    if result is not None and not is_empty(result):
        return {"phase": number, "title": title, "status": "done",
                "next": "Start Phase " + str(number + 1), "source": path}

    skip_decisions = has_decisions_file(path, number)
    first_empty = None
    for name, body in parts.items():
        if name == "Decisions" and skip_decisions:
            continue
        if is_empty(body):
            first_empty = name
            break
    if result is None and first_empty is None:
        # not written from the template: we can't tell, call it in progress
        return {"phase": number, "title": title, "status": "doing",
                "next": "Continue Phase " + str(number), "source": path}
    if first_empty:
        short_name = first_empty.split(" (")[0]          # drop "(real numbers ...)"
        step = "fill “" + short_name + "”"
    else:
        step = "finish it"
    return {"phase": number, "title": title, "status": "doing",
            "next": "Phase " + str(number) + ": " + step, "source": path}


def from_handoff(path):
    """HANDOFF.md -> the first '## Resume here' section."""
    parts = sections(read_text(path))
    for name, body in parts.items():
        if not name.lower().startswith("resume here"):
            continue
        what = clean(name.split(":", 1)[1] if ":" in name else name, 70)
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        # The newest note is usually at the BOTTOM of the section,
        # so for each kind of line we keep the last one we see.
        next_line = ""
        for prefix in ("**next", "**not done", "**not yet", "**open", "**goal"):
            for line in lines:
                if line.lower().startswith(prefix):
                    next_line = clean(line)
            if next_line:
                break
        if not next_line and lines:
            next_line = clean(lines[0])
        return {"resume": what, "next": next_line, "source": path}
    return None


def from_progress(path):
    """docs/PROGRESS.md with '## Phase N: name' and '**Status**: Complete'."""
    text = read_text(path)
    phases = []
    for name, body in sections(text).items():
        match = re.match(r"phase\s*(\d+)\s*[:\-–]\s*(.+)", name, re.IGNORECASE)
        if not match:
            continue
        status = re.search(r"\*\*Status\*\*:\s*([A-Za-z ]+)", body)
        done = bool(status) and status.group(1).strip().lower().startswith("complete")
        phases.append((int(match.group(1)), clean(match.group(2), 80), done))
    if not phases:
        return None
    for number, title, done in phases:
        if not done:
            return {"phase": number, "title": title, "status": "doing",
                    "next": "Phase " + str(number) + ": " + title, "source": path}
    number, title, done = phases[-1]
    return {"phase": number, "title": title, "status": "done",
            "next": "Start Phase " + str(number + 1), "source": path}


# ------------------------------------------------------------------
# One project
# ------------------------------------------------------------------

def read_project(repo, root):
    name = os.path.basename(repo)
    project = {"name": name, "rel": os.path.relpath(repo, root), "path": repo,
               "focus": FOCUS.get(name), "phase": None, "title": "", "status": "unknown",
               "next": "", "resume": "", "source": None}

    files = phase_files(repo)
    if files:
        number = max(files)
        project.update(from_phase_doc(files[number], number))

    progress = os.path.join(repo, "docs", "PROGRESS.md")
    if project["phase"] is None and os.path.exists(progress):
        found = from_progress(progress)
        if found:
            project.update(found)

    handoff = os.path.join(repo, "HANDOFF.md")
    if os.path.exists(handoff):
        found = from_handoff(handoff)
        if found:
            project["resume"] = found["resume"]
            project["next"] = found["next"] or project["next"]
            project["source"] = project["source"] or found["source"]
            if project["status"] == "unknown":
                project["status"] = "doing"

    if project["focus"] and project["status"] == "unknown":
        project["next"] = "No phase docs yet: add docs/PHASE_0.md"

    stamp = run(["git", "log", "-1", "--format=%ct"], repo)
    project["last_commit"] = int(stamp) if stamp.isdigit() else None
    project["branch"] = run(["git", "branch", "--show-current"], repo) or "?"
    return project


def has_info(project):
    return project["phase"] is not None or project["resume"] != ""


def build_board(root, now=None, show_all=False):
    root = os.path.abspath(os.path.expanduser(root))
    now = now or time.time()
    projects = [read_project(repo, root) for repo in find_repos(root)]
    shown = [p for p in projects if show_all or p["focus"] or has_info(p)]

    # Focus projects first (in FOCUS order), then most recently touched
    focus_order = list(FOCUS)

    def sort_key(p):
        if p["focus"]:
            return (0, focus_order.index(p["name"]), 0)
        return (1, 0, -(p["last_commit"] or 0))

    shown.sort(key=sort_key)
    return {"version": 1, "generated_at": int(now), "root": root,
            "scanned": len(projects), "projects": shown}


# ------------------------------------------------------------------
# Command line
# ------------------------------------------------------------------

def write_json(path, data):
    path = os.path.expanduser(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(temp, path)


def ago(seconds):
    if seconds is None:
        return "-"
    days = int(seconds // 86400)
    if days >= 1:
        return str(days) + "d ago"
    hours = int(seconds // 3600)
    return str(hours) + "h ago" if hours else "now"


def print_board(board, now):
    print("Phase Board  |  " + str(len(board["projects"])) + " of " + str(board["scanned"]) + " repos have phase info")
    print("-" * 78)
    for p in board["projects"]:
        tag = ("*" + p["focus"]) if p["focus"] else ""
        phase = ("P" + str(p["phase"])) if p["phase"] is not None else "--"
        last = ago(now - p["last_commit"]) if p["last_commit"] else "-"
        print("  " + phase.ljust(4) + p["status"].ljust(8) + p["name"][:30].ljust(31) + tag.ljust(10) + last)
        if p["next"]:
            print("        next: " + p["next"][:64])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phase Board backend")
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--out", default=OUT_FILE)
    parser.add_argument("--all", action="store_true", help="also list repos with no phase info")
    parser.add_argument("--print", action="store_true")
    args = parser.parse_args(argv)

    now = time.time()
    board = build_board(args.root, now, args.all)
    write_json(args.out, board)
    if args.print:
        print_board(board, now)
    return 0


if __name__ == "__main__":
    sys.exit(main())
