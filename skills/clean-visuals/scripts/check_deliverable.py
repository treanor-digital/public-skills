#!/usr/bin/env python3
"""Mechanical checks for a finished deliverable. Reads files, never changes them.

Usage:
  python3 check_deliverable.py FILE                     check a finished file
  python3 check_deliverable.py FILE --draft DRAFT       also compare with the approved draft
  python3 check_deliverable.py FILE --working           working draft: allow research tags

Reads .md, .txt, .html, .docx, and .pptx. Needs only the Python standard library.
Footnote pairing is checked for Markdown and HTML (not .docx/.pptx).
FAIL lines are defects. WARN lines need a person or agent to judge them.
Exit code: 0 no FAIL lines, 1 at least one FAIL line, 2 the file could not be read.

A clean result covers only these checks. It says nothing about whether a claim is
true, an argument holds, or a page looks right.
"""

import argparse
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

MAX_PART_BYTES = 50_000_000
STRICT_TAGS = ["not found after searching", "access-limited", "conflicting sources"]
SOFT_TAGS = ["not checked", "self-reported"]
PLACEHOLDERS = [
    r"click to add (?:title|subtitle|text)", r"\blorem\b", r"\bipsum\b", r"\bTODO\b",
    r"\[insert\b", r"\{\{[^{}\n]+\}\}", r"\[(?:company|date|client|name)\]", r"\bxxx\b",
]
BLOCK_TAGS = {"p", "div", "li", "tr", "td", "th", "br", "h1", "h2", "h3", "h4", "h5",
              "h6", "section", "table", "figcaption", "blockquote", "title", "text", "tspan"}


class Doc:
    def __init__(self, kind):
        self.kind = kind
        self.text = ""
        self.links = []
        self.missing_alt = []
        self.ref_links = set()
        self.ref_ids = set()
        self.code_ranges = []


class HTMLText(HTMLParser):
    def __init__(self, doc):
        super().__init__(convert_charrefs=True)
        self.doc, self.parts, self.skip, self.in_ref = doc, [], 0, False
        self.length = 0
        self.code_starts = []
        self.svg_stack = []
        self.in_svg_title = False

    def _emit(self, text):
        self.parts.append(text)
        self.length += len(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "code":
            self.code_starts.append(self.length)
        if tag == "svg":
            decorative = (
                (a.get("aria-hidden") or "").lower() == "true"
                or (a.get("role") or "").lower() in ("presentation", "none")
            )
            labeled = bool((a.get("aria-label") or "").strip()
                           or (a.get("aria-labelledby") or "").strip())
            self.svg_stack.append({"decorative": decorative, "labeled": labeled,
                                   "id": (a.get("id") or "").strip()})
        if tag == "title" and self.svg_stack:
            self.in_svg_title = True
        if tag in BLOCK_TAGS:
            self._emit("\n")
        if tag == "img" and "alt" not in a:
            self.doc.missing_alt.append(a.get("src") or "image")
        if re.fullmatch(r"ref-\d+", a.get("id") or ""):
            self.doc.ref_ids.add(a["id"])
        href = a.get("href") or ""
        if tag == "a" and re.fullmatch(r"#ref-\d+", href):
            self.doc.ref_links.add(href[1:])
            self.in_ref = True
        elif href:
            self.doc.links.append(href)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag == "code" and self.code_starts:
            self.doc.code_ranges.append((self.code_starts.pop(), self.length))
        if tag == "title" and self.in_svg_title:
            self.in_svg_title = False
        if tag == "svg" and self.svg_stack:
            info = self.svg_stack.pop()
            if not info["decorative"] and not info["labeled"]:
                label = f"svg #{info['id']}" if info["id"] else "inline svg"
                self.doc.missing_alt.append(label)
        if tag == "a":
            self.in_ref = False
        if tag in BLOCK_TAGS:
            self._emit("\n")

    def handle_data(self, data):
        if self.in_svg_title and self.svg_stack and data.strip():
            self.svg_stack[-1]["labeled"] = True
        if not self.skip and not self.in_ref:
            self._emit(data)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def read_part(archive, name):
    if archive.getinfo(name).file_size > MAX_PART_BYTES:
        raise ValueError(f"{name} is too large to check")
    data = archive.read(name)
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError(f"{name} contains a document type declaration")
    return ElementTree.fromstring(data)


def _pos_baseline(val):
    try:
        return float((val or "0").rstrip("%") or 0) > 0
    except ValueError:
        return False


def is_reference_mark(run):
    """True for a superscript run that holds only a number."""
    raised = any(
        (local(e.tag) == "vertAlign" and "superscript" in e.attrib.values())
        or (local(e.tag) == "rPr" and _pos_baseline(e.get("baseline")))
        for e in run.iter())
    text = "".join(e.text or "" for e in run.iter() if local(e.tag) == "t")
    return raised and re.fullmatch(r"[\d,\s]+", text) is not None


def _iter_para_runs(elem):
    for child in elem:
        tag = local(child.tag)
        if tag == "p":
            continue
        if tag == "r":
            yield child
        else:
            yield from _iter_para_runs(child)


def office_text(root, include_chart_values=False):
    lines = []
    for para in (e for e in root.iter() if local(e.tag) == "p"):
        out = []
        for node in _iter_para_runs(para):
            if not is_reference_mark(node):
                for e in node:
                    if local(e.tag) == "t":
                        out.append(e.text or "")
                    elif local(e.tag) in ("tab", "br"):
                        out.append(" ")
        lines.append("".join(out))
    if include_chart_values:
        for val in (e for e in root.iter() if local(e.tag) == "v" and (e.text or "").strip()):
            lines.append(val.text.strip())
    return "\n".join(lines)


def missing_alt(root, part):
    """Pictures and charts with no alt text and no decorative flag."""
    found = []
    for holder in root.iter():
        if local(holder.tag) not in ("pic", "graphicFrame", "inline", "anchor"):
            continue
        if local(holder.tag) == "graphicFrame" and not any(
                local(e.tag) == "chart" for e in holder.iter()):
            continue
        # A Word picture sits inside inline/anchor, whose docPr carries the alt text.
        if local(holder.tag) == "pic" and part.startswith("word/"):
            continue
        prop = next((e for e in holder.iter() if local(e.tag) in ("docPr", "cNvPr")), None)
        if prop is None or (prop.get("descr") or "").strip():
            continue
        if any(local(e.tag) == "decorative" and e.get("val") in ("1", "true")
               for e in prop.iter()):
            continue
        found.append(f"{prop.get('name') or 'object'} in {part}")
    return found


def load(path):
    suffix = path.suffix.lower()
    if suffix in (".md", ".markdown", ".txt"):
        doc = Doc("markdown" if suffix != ".txt" else "text")
        doc.text = path.read_text(encoding="utf-8")
        if doc.kind == "markdown":
            doc.text = re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", doc.text, flags=re.S | re.M)
            for alt, src in re.findall(r"!\[([^\]]*)\]\(([^)\s]+)", doc.text):
                if not alt.strip():
                    doc.missing_alt.append(src)
        return doc
    if suffix in (".html", ".htm"):
        doc = Doc("html")
        parser = HTMLText(doc)
        parser.feed(path.read_text(encoding="utf-8"))
        parser.close()
        doc.text = "".join(parser.parts)
        return doc
    patterns = {
        ".docx": r"word/(document|header\d*|footer\d*|footnotes|endnotes|charts/chart\d+)\.xml",
        ".pptx": r"ppt/(slides/slide|notesSlides/notesSlide|charts/chart)\d+\.xml",
    }
    if suffix not in patterns:
        raise ValueError(f"unsupported file type {suffix or '(none)'}")
    doc = Doc(suffix[1:])
    chunks = []
    with zipfile.ZipFile(path) as archive:
        names = [n for n in archive.namelist() if re.fullmatch(patterns[suffix], n)]
        if not names:
            raise ValueError("no document text found in the package")
        for name in sorted(names, key=lambda n: [int(x) if x.isdigit() else x
                                                 for x in re.split(r"(\d+)", n)]):
            root = read_part(archive, name)
            is_chart = "/charts/" in name
            chunks.append(office_text(root, include_chart_values=is_chart))
            if "notesSlides" not in name and not is_chart:
                doc.missing_alt += missing_alt(root, name)
        for name in archive.namelist():
            if name.endswith(".rels"):
                doc.links += [e.get("Target", "") for e in read_part(archive, name)
                              if e.get("TargetMode") == "External"]
    doc.text = "\n".join(chunks)
    return doc


def snippet(text, match):
    start, end = max(0, match.start() - 30), match.end() + 30
    return " ".join(text[start:end].split())


def numbers(text):
    text = re.sub(r"\[\^[^\]]+\]:?", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.M)
    found = re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", text)
    return {n.replace(",", "") for n in found}


def quotes(text):
    text = text.translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'"})
    unwrapped = re.sub(r"(?<!\n)\n(?!\n|\s*(?:\[\^|[-*+]\s|\d+[.)]\s|#|\||>))", " ", text)
    found = re.findall(r'"([^"\n]{12,})"', unwrapped)
    return [" ".join(q.split()) for q in found], " ".join(text.split())


def check(doc, draft=None, working=False):
    fails, warns = [], []
    text = doc.text

    if doc.kind == "markdown":
        defs = set(re.findall(r"^\[\^([^\]]+)\]:", text, flags=re.M))
        body = re.sub(r"^\[\^[^\]]+\]:", "", text, flags=re.M)
        refs = set(re.findall(r"\[\^([^\]]+)\]", body))
    else:
        for m in re.finditer(r"\[\^[^\]\s]+\]", text):
            fails.append(f"literal footnote syntax: {snippet(text, m)}")
        defs, refs = doc.ref_ids, doc.ref_links
    fails += [f"footnote {r} has no reference entry" for r in sorted(refs - defs)]
    warns += [f"reference {d} is never cited" for d in sorted(defs - refs)]

    if not working:
        for m in re.finditer(r"\[\d+ URLs?, \d+ origins?\]", text, flags=re.I):
            fails.append(f"raw research tag: {snippet(text, m)}")
        for tag in STRICT_TAGS:
            for m in re.finditer(rf"(`?)\b{re.escape(tag)}\b(`?)", text, flags=re.I):
                fails.append(f"raw research tag: {snippet(text, m)}")
        for tag in SOFT_TAGS:
            for m in re.finditer(rf"(`?)\b{re.escape(tag)}\b(`?)", text, flags=re.I):
                in_code = any(s <= m.start() and m.end() <= e for s, e in doc.code_ranges)
                if (m.group(1) and m.group(2)) or in_code:
                    fails.append(f"raw research tag: {snippet(text, m)}")
                else:
                    warns.append(f"possible research tag: {snippet(text, m)}")

    for pattern in PLACEHOLDERS:
        flags = 0 if "TODO" in pattern else re.I
        for m in re.finditer(pattern, text, flags=flags):
            fails.append(f"placeholder: {snippet(text, m)}")

    if re.search(r"[?&]utm_\w+=", text) or any(
            re.search(r"[?&]utm_\w+=", link) for link in doc.links):
        fails.append("a link still has utm_ tracking parameters")

    dashes = text.count("\u2014")
    if dashes:
        warns.append(f"{dashes} em dash(es); leave any inside a direct quote")
    warns += [f"no alt text: {item}" for item in doc.missing_alt]

    if draft is not None:
        before, after = numbers(draft.text), numbers(text)
        lost = sorted(before - after)
        new = sorted(after - before)
        if lost:
            warns.append("numbers in the draft but not here: " + ", ".join(lost))
        if new:
            warns.append("numbers here but not in the draft: " + ", ".join(new))
        _, flat = quotes(text)
        for quote in quotes(draft.text)[0]:
            if quote not in flat:
                warns.append(f'quoted text changed or missing: "{quote[:80]}"')
    return fails, warns


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mechanical checks for a finished deliverable.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--draft", type=Path, help="approved draft to compare with")
    parser.add_argument("--working", action="store_true", help="allow raw research tags")
    args = parser.parse_args(argv)
    try:
        doc = load(args.file)
        draft = load(args.draft) if args.draft else None
    except (OSError, ValueError, KeyError, zipfile.BadZipFile,
            ElementTree.ParseError) as error:
        print(f"ERROR could not check the file: {error}", file=sys.stderr)
        return 2
    fails, warns = check(doc, draft, args.working)
    for item in fails:
        print(f"FAIL {item}")
    for item in warns:
        print(f"WARN {item}")
    print(f"{len(fails)} FAIL, {len(warns)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
