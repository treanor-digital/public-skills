#!/usr/bin/env python3
"""Re-open each web source and report whether a saved excerpt is still present.

Usage:
  python3 check_sources.py sources.csv
  python3 check_sources.py sources.json
  python3 check_sources.py sources.csv --timeout 20

Reads a source list (CSV or JSON). Each row needs id, url, and excerpt.
Optional column: locator.

For each row the script fetches the URL and looks for the excerpt after
folding case and spacing. Results:
  match         the excerpt is still on the page
  not found     the page opened but the excerpt is gone
  unreachable   the page could not be opened or read

HTML, CSV, and XLSX use the Python standard library. PDF reading uses pypdf
or PyMuPDF when one of them is installed. Without those libraries, PDF rows
are marked unreachable and the rest of the list still runs.

This check only confirms that the saved text is present. It does not confirm
that the passage supports the claim.

Exit code: 0 every row is match, 1 at least one row is not found or
unreachable, 2 the source list could not be read.
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

USER_AGENT = "TreanorDigital-source-check/1.0"
MAX_BYTES = 20_000_000
SKIP_TAGS = {"script", "style", "noscript"}


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1
        if tag in {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "td", "th"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def fold(text):
    text = html.unescape(text or "")
    text = text.replace("\u00a0", " ").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip().lower()


def excerpt_present(excerpt, page_text):
    needle = fold(excerpt)
    haystack = fold(page_text)
    return bool(needle) and needle in haystack


def html_text(body):
    parser = VisibleText()
    parser.feed(body.decode("utf-8", errors="replace"))
    parser.close()
    return " ".join(parser.parts)


def csv_text(body):
    sample = body.decode("utf-8", errors="replace")
    rows = csv.reader(io.StringIO(sample))
    return " ".join(" ".join(cell for cell in row) for row in rows)


def xlsx_text(body):
    texts = []
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        names = archive.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
            ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for item in root.findall("m:si", ns):
                shared.append("".join(node.text or "" for node in item.iter() if node.text))
        for name in names:
            if not name.startswith("xl/worksheets/") or not name.endswith(".xml"):
                continue
            root = ElementTree.fromstring(archive.read(name))
            ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for cell in root.findall(".//m:c", ns):
                value = cell.find("m:v", ns)
                inline = cell.find("m:is", ns)
                if inline is not None:
                    texts.append("".join(node.text or "" for node in inline.iter() if node.text))
                elif value is not None and value.text:
                    if cell.get("t") == "s":
                        try:
                            texts.append(shared[int(value.text)])
                        except (ValueError, IndexError):
                            texts.append(value.text)
                    else:
                        texts.append(value.text)
    return " ".join(texts)


def pdf_text(body):
    try:
        from pypdf import PdfReader
    except ImportError:
        PdfReader = None
    if PdfReader is not None:
        reader = PdfReader(io.BytesIO(body))
        return " ".join((page.extract_text() or "") for page in reader.pages)
    pymupdf = None
    try:
        import pymupdf as pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            pymupdf = None
    if pymupdf is None:
        raise RuntimeError("PDF needs pypdf or PyMuPDF")
    document = pymupdf.open(stream=body, filetype="pdf")
    try:
        return " ".join(page.get_text() for page in document)
    finally:
        document.close()


def kind_of(url, content_type, body):
    path = url.lower().split("?", 1)[0]
    ctype = (content_type or "").lower()
    if body[:5] == b"%PDF-" or "pdf" in ctype or path.endswith(".pdf"):
        return "pdf"
    if path.endswith((".xlsx", ".xlsm")) or "spreadsheet" in ctype or "excel" in ctype:
        return "xlsx"
    if body[:2] == b"PK" and (path.endswith(".xlsx") or "sheet" in ctype):
        return "xlsx"
    if "csv" in ctype or path.endswith(".csv"):
        return "csv"
    return "html"


def page_text(url, content_type, body):
    kind = kind_of(url, content_type, body)
    if kind == "pdf":
        return pdf_text(body)
    if kind == "xlsx":
        return xlsx_text(body)
    if kind == "csv":
        return csv_text(body)
    return html_text(body)


def fetch(url, timeout):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise RuntimeError("source is larger than 20 MB")
        return body, response.headers.get("Content-Type") or ""


def load_rows(path):
    raw = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() == ".json":
        data = json.loads(raw)
        if isinstance(data, dict):
            data = data.get("sources") or data.get("rows") or []
        if not isinstance(data, list):
            raise ValueError("JSON source list must be an array")
        rows = data
    else:
        rows = list(csv.DictReader(io.StringIO(raw)))
    cleaned = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"row {index} is not an object")
        cleaned.append({
            "id": str(row.get("id") or index),
            "url": str(row.get("url") or "").strip(),
            "excerpt": str(row.get("excerpt") or "").strip(),
            "locator": str(row.get("locator") or "").strip(),
        })
    return cleaned


def check_row(row, timeout, cache):
    url = row["url"]
    excerpt = row["excerpt"]
    if not url or not excerpt:
        return "unreachable", "row needs a url and an excerpt"
    if url not in cache:
        try:
            body, content_type = fetch(url, timeout)
            cache[url] = (page_text(url, content_type, body), None)
        except (HTTPError, URLError, TimeoutError, RuntimeError, ValueError, OSError) as error:
            cache[url] = (None, f"{type(error).__name__}: {error}")
        except Exception as error:  # unreadable PDF, broken zip, parse error
            cache[url] = (None, f"{type(error).__name__}: {error}")
    text, error = cache[url]
    if text is None:
        return "unreachable", error
    if excerpt_present(excerpt, text):
        return "match", ""
    return "not found", ""


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check saved excerpts against live sources.")
    parser.add_argument("source_list", help="CSV or JSON file with id, url, and excerpt")
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args(argv)
    try:
        rows = load_rows(args.source_list)
    except (OSError, ValueError, json.JSONDecodeError, csv.Error) as error:
        print(f"could not read source list: {error}", file=sys.stderr)
        return 2
    cache = {}
    counts = {"match": 0, "not found": 0, "unreachable": 0}
    for row in rows:
        result, note = check_row(row, args.timeout, cache)
        counts[result] += 1
        extra = f" ({note})" if note else ""
        locator = f" [{row['locator']}]" if row["locator"] else ""
        print(f"{row['id']}: {result}{locator}{extra}")
        print(f"  {row['url']}")
        print(f"  excerpt: {row['excerpt'][:120]}")
    print(
        f"{counts['match']} match, {counts['not found']} not found, "
        f"{counts['unreachable']} unreachable"
    )
    print("A match means the saved text is present. It does not mean the passage supports the claim.")
    return 0 if counts["not found"] == 0 and counts["unreachable"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
