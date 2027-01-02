"""Run with: python3 -m unittest discover tests"""
import csv
import importlib.util
import io
import json
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/grounded-research/scripts/check_sources.py"
spec = importlib.util.spec_from_file_location("check_sources", SCRIPT)
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

HTML_PAGE = b"""<!doctype html>
<html><body>
<p>Organic sessions were 12,480 in March 2026.</p>
<p>Search Console listed 86 queries with a click drop.</p>
</body></html>
"""
CSV_PAGE = b"month,leads\n2026-03,42\n2026-04,39\n"
MISSING_PAGE = b"<html><body><p>This page no longer carries the saved figure.</p></body></html>"


def make_xlsx(shared_text):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>',
        )
        archive.writestr(
            "xl/sharedStrings.xml",
            (
                '<?xml version="1.0"?>'
                '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f"<si><t>{shared_text}</t></si></sst>"
            ),
        )
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            (
                '<?xml version="1.0"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData>'
                "</worksheet>"
            ),
        )
    return buffer.getvalue()


XLSX_PAGE = make_xlsx("CRM lead count for March 2026 is 42")
PDF_PAGE = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        routes = {
            "/page.html": ("text/html; charset=utf-8", HTML_PAGE),
            "/missing.html": ("text/html; charset=utf-8", MISSING_PAGE),
            "/leads.csv": ("text/csv; charset=utf-8", CSV_PAGE),
            "/leads.xlsx": (
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                XLSX_PAGE,
            ),
            "/report.pdf": ("application/pdf", PDF_PAGE),
        }
        if self.path not in routes:
            self.send_error(404)
            return
        content_type, body = routes[self.path]
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SourceCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address
        cls.base = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write_csv(self, rows):
        path = self.dir / "sources.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["id", "url", "excerpt", "locator"])
            writer.writeheader()
            writer.writerows(rows)
        return path

    def run_check(self, path):
        from contextlib import redirect_stdout, redirect_stderr
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cs.main([str(path)])
        return code, out.getvalue() + err.getvalue()

    def test_html_csv_xlsx_match_and_missing(self):
        path = self.write_csv([
            {"id": "ga4", "url": f"{self.base}/page.html",
             "excerpt": "Organic sessions were 12,480 in March 2026.", "locator": "GA4 note"},
            {"id": "gsc", "url": f"{self.base}/leads.csv",
             "excerpt": "2026-03 42", "locator": "CRM csv"},
            {"id": "crm", "url": f"{self.base}/leads.xlsx",
             "excerpt": "CRM lead count for March 2026 is 42", "locator": "sheet1"},
            {"id": "gone", "url": f"{self.base}/missing.html",
             "excerpt": "Organic sessions were 12,480 in March 2026.", "locator": ""},
            {"id": "dead", "url": f"{self.base}/no-such-page",
             "excerpt": "anything", "locator": ""},
        ])
        code, out = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("ga4: match", out)
        self.assertIn("gsc: match", out)
        self.assertIn("crm: match", out)
        self.assertIn("gone: not found", out)
        self.assertIn("dead: unreachable", out)
        self.assertIn("does not mean the passage supports the claim", out)

    def test_json_list_all_match(self):
        path = self.dir / "sources.json"
        path.write_text(json.dumps([
            {"id": "ga4", "url": f"{self.base}/page.html",
             "excerpt": "Search Console listed 86 queries with a click drop."},
        ]), encoding="utf-8")
        code, out = self.run_check(path)
        self.assertEqual(code, 0)
        self.assertIn("ga4: match", out)

    def test_pdf_without_libraries_is_unreachable(self):
        path = self.write_csv([
            {"id": "pdf", "url": f"{self.base}/report.pdf",
             "excerpt": "anything", "locator": "p1"},
        ])
        code, out = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("pdf: unreachable", out)
        self.assertTrue("pypdf" in out or "PyMuPDF" in out or "PDF" in out)

    def test_unreadable_list(self):
        code, out = self.run_check(self.dir / "missing.csv")
        self.assertEqual(code, 2)
        self.assertIn("could not read source list", out)


if __name__ == "__main__":
    unittest.main()
