#!/usr/bin/env python3
"""Copy the owner's lesson notes from llms/learning into the AI Map.

Usage: python3 docs/build_notes.py ../llms/learning

For every lesson README with a `**Map id:** `X`` line it collects
  - the README's own "## Notes" section,
  - any other *.md file directly in the lesson folder,
  - every *.md file under the lesson's notes/ folder,
then writes them as Markdown into the NOTES block of docs/ai-map.html.
Images the notes reference are copied to docs/notes-assets/<id>/ and their
links rewritten, so the page can serve them as its own files.
It also prints the Started/Finished checkboxes, to compare with the map's progress.
"""
import json, re, shutil, sys
from pathlib import Path

REPO = "https://github.com/stanimirdim92/llms/blob/main/"
HERE = Path(__file__).resolve().parent
PAGE = HERE / "ai-map.html"
ASSETS = HERE / "notes-assets"
ID_RE = re.compile(r"\*\*Map id:\*\*\s*`([^`]+)`")
IMG_RE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)(\))|(<img[^>]*\bsrc=[\"'])([^\"']+)([\"'])")
START, END = "/* notes:start */", "/* notes:end */"


def notes_section(text):
    m = re.search(r"^## Notes[ \t]*\n", text, re.M)
    return text[m.end():].strip() if m else ""


def status(text):
    s = lambda w: bool(re.search(rf"^- \[[xX]\] {w}", text, re.M))
    return "done" if s("Finished") else "doing" if s("Started") else ""


def main(learning):
    learning = Path(learning).resolve()
    root = learning.parent
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    notes, states = {}, {}
    for readme in sorted(learning.rglob("README.md")):
        text = readme.read_text(encoding="utf8")
        m = ID_RE.search(text)
        if not m:
            continue
        mid, folder = m.group(1), readme.parent
        states[mid] = status(text)
        parts = []
        own = notes_section(text)
        if own:
            parts.append((readme, own))
        extra = [p for p in folder.glob("*.md") if p.name != "README.md"]
        nd = folder / "notes"
        if nd.is_dir():
            extra += sorted(nd.rglob("*.md"))
        for p in extra:
            body = p.read_text(encoding="utf8").strip()
            if body:
                parts.append((p, f"### {p.stem}\n\n{body}"))
        if not parts:
            continue
        used = set()

        def fix(md, src):
            def rep(mm):
                pre, url, post = (mm.group(1), mm.group(2), mm.group(3)) if mm.group(1) else (mm.group(4), mm.group(5), mm.group(6))
                if re.match(r"[a-z]+:", url, re.I):
                    return mm.group(0)
                f = (src.parent / url).resolve()
                if not f.is_file():
                    return mm.group(0)
                name, n = f.name, 1
                while name in used:
                    name, n = f"{f.stem}-{n}{f.suffix}", n + 1
                used.add(name)
                (ASSETS / mid).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, ASSETS / mid / name)
                return f"{pre}notes-assets/{mid}/{name}{post}"
            return IMG_RE.sub(rep, md)

        md = "\n\n".join(fix(body, src) for src, body in parts)
        notes[mid] = {"md": md, "src": REPO + readme.relative_to(root).as_posix()}

    blob = json.dumps(notes, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE.read_text(encoding="utf8")
    a, b = page.index(START), page.index(END)
    page = page[:a] + START + "\nconst NOTES=" + blob + ";\n" + page[b:]
    PAGE.write_text(page, encoding="utf8")
    print(f"{len(notes)} lessons with notes:", ", ".join(notes))
    print("Status in the READMEs:", {k: v for k, v in states.items() if v})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../llms/learning")
