#!/usr/bin/env python3
"""Keep the Obsidian "library" vault's copies of documentation up to date.

Downloads each source's pages as Markdown and changes only what differs from the
copy in the vault: new pages are added, changed pages rewritten, pages the site
removed are deleted. Unchanged pages are left alone, so iCloud has nothing to sync.
Every run that changes something adds a section to "_Recent changes".

.zshrc starts this in the background when a terminal opens, if the last update
was over 6.5 days ago. (Not a LaunchAgent: macOS lets background jobs create
files in iCloud Drive but not change them, and the terminal app may.)
Run it now with:  library-sync.py --force      Log: ~/Library/Logs/library-sync.log

To add a source: add a Source to SOURCES, with a pick() that chooses pages from
the site's llms.txt index and the folder each one goes in.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import fcntl
import os
import pathlib
import re
import subprocess
import sys
import time
import traceback
import urllib.request
from dataclasses import dataclass
from typing import Callable

HOME = pathlib.Path.home()
VAULT = HOME / "Library/Mobile Documents/iCloud~md~obsidian/Documents/library"
STATE = HOME / ".local/state/library-sync"
EVERY = dt.timedelta(days=6, hours=12)   # a week, with slack for the daily check
ALERT_AFTER = dt.timedelta(days=10)      # notify if no successful run for this long
KEEP_CHANGES = 12                        # dated sections kept in "_Recent changes"
UA = "Mozilla/5.0 (docs-to-markdown sync)"


@dataclass
class Source:
    provider: str      # top folder in the vault, e.g. "Anthropic"
    name: str          # folder under it, e.g. "Claude Code"
    index: str         # the site's llms.txt
    pick: Callable     # (headings by level, page title) -> (folder, group) or None


# --- Anthropic ----------------------------------------------------------------
CC_SECTIONS = {"Getting started", "Build with Claude Code", "Configuration", "Reference"}
CC_PLUGIN_GROUPS = {"Plugins", "Use plugins", "Mods", "Troubleshooting"}
CC_ADMIN_TITLES = {"Authentication", "Configure auto mode", "Manage costs effectively",
                   "Security", "Data usage"}


def claude_code(h, title):
    sec, grp = h.get(2), h.get(4)
    keep = (sec in CC_SECTIONS
            or (sec == "Plugins" and grp in CC_PLUGIN_GROUPS)
            or (sec == "Administration" and title in CC_ADMIN_TITLES))
    return (sec, sec if grp in (None, sec) else f"{sec} / {grp}") if keep else None


HC_SECTIONS = {  # help-center section -> folder
    "Pro, Max, and Ultra plans": "Plans and usage",
    "Claude": "Using Claude",
    "Claude Desktop": "Claude Desktop",
    "Claude Mobile apps": "Claude Mobile apps",
    "Claude Code": "Claude Code",
    "Claude Cowork": "Claude Cowork",
    "Claude in Chrome": "Claude in Chrome",
    "Connectors": "Connectors",
}
HC_SKIP = re.compile(r"Contest|JCT|Japanese customers|Government|Microsoft Foundry|Salesforce"
                     r"|Shop Pay|Link by Stripe|for your organization", re.I)


def claude_help(h, title):
    folder = HC_SECTIONS.get(h.get(3))
    if h.get(2) != "English" or not folder or HC_SKIP.search(title):
        return None
    return folder, folder


SOURCES = [
    Source("Anthropic", "Claude Code", "https://code.claude.com/docs/llms.txt", claude_code),
    Source("Anthropic", "Help Center", "https://support.claude.com/llms.txt", claude_help),
]


# --- helpers ------------------------------------------------------------------
def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def unescape(t):
    return re.sub(r"\\(.)", r"\1", t).strip()


def safe_name(t):
    t = re.sub(r'[\\/:*?"<>|#^\[\]]', " ", t)
    return re.sub(r"\s+", " ", t).strip(" .")[:120]


def web_url(u):
    return re.sub(r"\.md(?=$|#)", "", u)


def page_key(u):
    """Stable key for a doc URL, used to match links to saved pages."""
    u = u.split("#")[0]
    if m := re.search(r"support\.claude\.com/[a-z-]+/articles/(\d+)", u):
        return "claude-help:" + m[1]
    return re.sub(r"^https?://|\.md$|/$", "", u)


def write(path, text):
    """Atomic write, so iCloud and Obsidian never see a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_if_changed(path, text):
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    write(path, text)
    return True


FRONT = re.compile(r"\A---\n.*?\n---\n\n?", re.S)


def split_front(text):
    m = FRONT.match(text)
    return (m[0], text[m.end():]) if m else ("", text)


# --- index parsing ------------------------------------------------------------
ITEM = re.compile(r"^- \[(.+?)\]\((https?://[^)\s]+)\)(?::\s*(.*))?$")
HEAD = re.compile(r"^(#{1,6})\s+(.*)$")


def parse_index(src, text):
    pages, h = [], {}
    for line in text.splitlines():
        if m := HEAD.match(line):
            level = len(m[1])
            h = {k: v for k, v in h.items() if k < level}
            h[level] = unescape(m[2])
        elif m := ITEM.match(line):
            title = unescape(m[1])
            if picked := src.pick(h, title):
                folder, group = picked
                pages.append(dict(src=src, folder=safe_name(folder), group=group, title=title,
                                  url=m[2], desc=(m[3] or "").strip(), key=page_key(m[2])))
    return pages


# --- Markdown cleanup -----------------------------------------------------------
def slugify(h):
    h = re.sub(r"[`*_~]|\[([^\]]*)\]\([^)]*\)", lambda m: m[1] or "", h).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", h))


def heading_map(md):
    out, fence = {}, False
    for line in md.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and (m := re.match(r"^#{1,6}\s+(.*?)\s*#*$", line)):
            out.setdefault(slugify(m[1]), m[1])
    return out


def obsidian_heading(h):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    return re.sub(r"[#|^\[\]]", " ", h).strip()


LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)\)")


def rewrite_links(md, me, by_key, headings):
    """Links to saved pages become Obsidian links; others point at the web page."""
    def repl(m):
        text, url = m[1], m[2]
        anchor = url.split("#", 1)[1] if "#" in url else ""
        target = me if url.startswith("#") else by_key.get(page_key(url))
        if target is None:
            return f"[{text}]({web_url(url)})" if url.startswith("http") else m[0]
        path = "" if target is me else target["rel"]
        if anchor and (h := headings.get(target["key"], {}).get(anchor)):
            path += f"#{obsidian_heading(h)}"
        if not path:
            return m[0]
        label = text.replace("|", "\\|").replace("[", "(").replace("]", ")")
        return f"[[{path}|{label}]]"

    out, fence = [], False
    for line in md.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            out.append(line)
        else:
            out.append(line if fence else LINK.sub(repl, line))
    return "\n".join(out)


def fetch(p):
    url = p["url"]
    md = get(url if url.endswith(".md") else url + ".md")
    if md.lstrip().startswith("<"):
        # Some pages moved; the HTML names where the Markdown copy lives.
        hint = re.search(r"available as Markdown at (/\S+?\.md)", md)
        if not hint:
            raise ValueError("not a doc page")
        md = get(re.match(r"https?://[^/]+", url)[0] + hint[1])
        if md.lstrip().startswith("<"):
            raise ValueError("no Markdown version")
    md = re.sub(r"\A> ## Documentation Index\n(?:>.*\n)*\s*", "", md).strip()
    # Help-center images carry a signature that changes every fetch and expires;
    # the plain address works and never changes.
    return re.sub(r"(https://downloads\.intercomcdn\.com/[^\s)?]+)\?[^\s)]*", r"\1", md)


# --- the sync -------------------------------------------------------------------
def sync(vault):
    today = dt.date.today().isoformat()
    if not vault.parent.is_dir():
        raise RuntimeError(f"Obsidian's iCloud folder is missing: {vault.parent}")

    pages = []
    for src in SOURCES:
        found = parse_index(src, get(src.index))
        if not found:
            raise RuntimeError(f"{src.provider}/{src.name}: no pages in {src.index}")
        pages += found

    used = set()
    for p in pages:
        base, name = f"{p['src'].provider}/{p['src'].name}/{p['folder']}", safe_name(p["title"])
        while f"{base}/{name}".lower() in used:
            name += " (2)"
        used.add(f"{base}/{name}".lower())
        p["rel"] = f"{base}/{name}"
        p["file"] = vault / f"{p['rel']}.md"

    bodies, failed = {}, []
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(fetch, p): p for p in pages}
        for f in cf.as_completed(futs):
            try:
                bodies[futs[f]["key"]] = f.result()
            except Exception as e:
                failed.append((futs[f], e))
    if len(failed) > max(5, len(pages) // 10):
        raise RuntimeError(f"{len(failed)} of {len(pages)} pages failed to download; "
                           "changed nothing. First: " + str(failed[0][1]))

    # A page that failed this time keeps its current copy, if it has one.
    for p, _ in failed:
        if p["file"].exists():
            bodies[p["key"]] = split_front(p["file"].read_text(encoding="utf-8"))[1].strip()

    # Refuse to delete a large share of a source: more likely a broken index.
    for src in SOURCES:
        folder = vault / src.provider / src.name
        have = [f for f in folder.rglob("*.md") if not f.name.startswith(("_", "."))] \
            if folder.exists() else []
        keep = sum(p["src"] is src and p["key"] in bodies for p in pages)
        if have and keep < 0.7 * len(have):
            raise RuntimeError(f"{src.provider}/{src.name} would drop from {len(have)} to "
                               f"{keep} pages; changed nothing")

    saved = [p for p in pages if p["key"] in bodies]
    by_key = {p["key"]: p for p in saved}
    headings = {k: heading_map(b) for k, b in bodies.items()}
    added, changed, removed, wanted = [], [], [], set()

    for p in saved:
        body = rewrite_links(bodies[p["key"]], p, by_key, headings).strip()
        old = p["file"].read_text(encoding="utf-8") if p["file"].exists() else None
        old_front, old_body = split_front(old) if old else ("", "")
        if old is None:
            added.append(p)
            date = today
        elif old_body.strip() != body:
            changed.append(p)
            date = today
        else:
            m = re.search(r"^(?:updated|fetched): (\S+)", old_front, re.M)
            date = m[1] if m else today
        text = f"---\nsource: {web_url(p['url'])}\nupdated: {date}\n---\n\n{body}\n"
        if text != old:
            write(p["file"], text)
        wanted.add(p["file"])

    # Index notes: one per source, one per provider, and the vault's start page.
    providers = {}
    for src in SOURCES:
        mine = [p for p in pages if p["src"] is src]
        n = sum(p["key"] in bodies for p in mine)
        site = re.sub(r"^https?://|/llms\.txt$", "", src.index)
        lines, group = [f"# {src.name}", "", f"From {site}. {n} pages.", ""], None
        for p in mine:
            if p["group"] != group:
                group = p["group"]
                lines += ["", f"## {group}", ""]
            desc = f" — {p['desc']}" if p["desc"] else ""
            if p["key"] in bodies:
                lines.append(f"- [[{p['rel']}|{p['title']}]]{desc}")
            else:
                lines.append(f"- [{p['title']}]({web_url(p['url'])}) (web only){desc}")
        idx = vault / src.provider / src.name / f"_{src.name} index.md"
        write_if_changed(idx, "\n".join(lines) + "\n")
        wanted.add(idx)
        providers.setdefault(src.provider, []).append(
            f"- [[{src.provider}/{src.name}/_{src.name} index|{src.name}]] — {n} pages")

    for prov, lines in providers.items():
        write_if_changed(vault / prov / f"_{prov} index.md", f"# {prov}\n\n" + "\n".join(lines) + "\n")

    # Pages the sites no longer list (or that we no longer pick) go away.
    for src in SOURCES:
        folder = vault / src.provider / src.name
        for f in sorted(folder.rglob("*.md")) if folder.exists() else []:
            if f not in wanted and not f.name.startswith("."):
                f.unlink()
                if not f.name.startswith("_"):
                    removed.append(f"{f.stem} ({src.provider} / {src.name})")
        for d in sorted((d for d in folder.rglob("*") if d.is_dir()), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()

    recent = vault / "_Recent changes.md"
    if added or changed or removed:
        items = {"Added": [f"- [[{p['rel']}|{p['title']}]]" for p in added],
                 "Changed": [f"- [[{p['rel']}|{p['title']}]]" for p in changed],
                 "Removed": [f"- {r}" for r in removed]}
        old = recent.read_text(encoding="utf-8") if recent.exists() else ""
        older = re.split(r"(?m)^(?=## )", old)[1:]
        if older and older[0].startswith(f"## {today}\n"):  # another run today: merge
            prev, label = {k: [] for k in items}, None
            for line in older.pop(0).splitlines():
                if m := re.match(r"\*\*(\w+)\*\*$", line):
                    label = m[1]
                elif line.startswith("- ") and label in prev:
                    prev[label].append(line)
            items = {k: prev[k] + [x for x in v if x not in prev[k]] for k, v in items.items()}
        sec = [f"## {today}", ""]
        for label, lines in items.items():
            if lines:
                sec += [f"**{label}**", ""] + lines + [""]
        write(recent, "# Recent changes\n\nWhat each update added, changed or removed.\n\n"
              + "\n".join(sec) + "\n" + "".join(older[:KEEP_CHANGES - 1]))

    links = "\n".join(f"- [[{prov}/_{prov} index|{prov}]] — "
                      + ", ".join(s.name for s in SOURCES if s.provider == prov)
                      for prov in providers)
    write_if_changed(vault / "_Start here.md", (
        "# Library\n\n"
        "Offline copies of documentation, updated weekly by `~/.dotfiles/obsidian/library-sync.py`. "
        "Don't edit here: the next update overwrites it. Write your own notes in your main vault.\n\n"
        f"Last checked: {today} · [[_Recent changes|Recent changes]]\n\n{links}\n"))

    notes = [f"{p['title']}: {e}" for p, e in failed]
    return len(saved), len(added), len(changed), len(removed), notes


def notify(msg):
    subprocess.run(["osascript", "-e", "on run argv", "-e",
                    'display notification (item 1 of argv) with title "Library sync"',
                    "-e", "end run", msg], check=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--force", action="store_true", help="run now, even if run this week")
    ap.add_argument("--vault", type=pathlib.Path, default=VAULT, help="vault folder (for tests)")
    args = ap.parse_args()

    STATE.mkdir(parents=True, exist_ok=True)
    lock = open(STATE / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0  # another run is in progress

    last_file = STATE / "last-success"
    last = dt.datetime.fromisoformat(last_file.read_text().strip()) if last_file.exists() else None
    now = dt.datetime.now()
    if not args.force and args.vault == VAULT and last and now - last < EVERY:
        return 0

    stamp = now.strftime("%Y-%m-%d %H:%M")
    try:
        saved, added, changed, removed, notes = sync(args.vault)
    except Exception as e:
        print(f"{stamp} FAILED: {e}", flush=True)
        traceback.print_exc()
        if args.vault == VAULT and (not last or now - last > ALERT_AFTER):
            notify(f"Docs haven't updated since {last:%b %d}." if last else "Docs update failed.")
        return 1
    if args.vault == VAULT:
        last_file.write_text(now.isoformat(timespec="seconds"))
    print(f"{stamp} {saved} pages: {added} added, {changed} changed, {removed} removed", flush=True)
    for n in notes:
        print(f"  web only: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
