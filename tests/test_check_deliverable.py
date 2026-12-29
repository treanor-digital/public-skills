"""Run with: python3 -m unittest discover tests"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/clean-visuals/scripts/check_deliverable.py"
spec = importlib.util.spec_from_file_location("check_deliverable", SCRIPT)
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
WP = 'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
P = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, name, content):
        path = self.dir / name
        if isinstance(content, dict):
            with zipfile.ZipFile(path, "w") as archive:
                for part, xml in content.items():
                    archive.writestr(part, xml)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def run_check(self, name, content, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cd.main([str(self.write(name, content)), *map(str, args)])
        return code, out.getvalue()


class TextChecks(Base):
    def test_clean_markdown(self):
        code, out = self.run_check("a.md", "Sales rose 4%.[^1]\n\n[^1]: Census. https://x.gov\n")
        self.assertEqual((code, out.strip()), (0, "0 FAIL, 0 WARN"))

    def test_orphaned_footnotes(self):
        code, out = self.run_check("a.md", "Up.[^1]\n\n[^2]: Census.\n")
        self.assertEqual(code, 1)
        self.assertIn("footnote 1 has no reference entry", out)
        self.assertIn("reference 2 is never cited", out)

    def test_tags_fail_unless_working(self):
        text = "Share is `not checked`. [4 URLs, 1 origin]"
        self.assertEqual(self.run_check("a.md", text)[0], 1)
        self.assertEqual(self.run_check("a.md", text, "--working")[0], 0)

    def test_ordinary_words_only_warn(self):
        code, out = self.run_check("a.md", "The bag was not checked at the gate.")
        self.assertEqual(code, 0)
        self.assertIn("possible research tag", out)

    def test_placeholders_and_tracking(self):
        for bad in ("Dear {{name}}", "TODO: add", "Lorem ipsum", "https://x.com/?utm_source=a"):
            self.assertEqual(self.run_check("a.md", bad)[0], 1, bad)
        self.assertEqual(self.run_check("a.md", "My todo list is short.")[0], 0)

    def test_code_blocks_are_ignored(self):
        self.assertEqual(self.run_check("a.md", "Hi\n\n```\n{{title}} [^9]\n```\n")[0], 0)

    def test_html(self):
        page = ('<section id="ref-list"><p>Up 4%<sup><a href="#ref-1">1</a></sup> [^2]</p>'
                '<img src="c.png"><img src="d.png" alt=""></section>')
        code, out = self.run_check("a.html", page)
        self.assertEqual(code, 1)
        self.assertIn("footnote ref-1 has no reference entry", out)
        self.assertNotIn("ref-list", out)
        self.assertIn("literal footnote syntax", out)
        self.assertIn("no alt text: c.png", out)
        self.assertNotIn("d.png", out)

    def test_html_code_tags_and_svg(self):
        draft = self.write("d.md", "Revenue rose 15%. Targets: 0, 25, 50.")
        page = (
            '<p>Revenue rose 15%. Status: <code>not checked</code> and access-limited.</p>'
            '<svg id="rev-chart"><text>0</text><text>25</text><text>50</text></svg>'
            '<svg aria-label="Accessible chart"><text>15</text></svg>'
            '<svg aria-hidden="true"><rect width="10" height="10"/></svg>'
            '<svg><title>Titled chart</title></svg>'
        )
        code, out = self.run_check("a.html", page, "--draft", draft)
        self.assertEqual(code, 1)
        self.assertIn("FAIL raw research tag", out)
        self.assertIn("access-limited", out)
        self.assertNotIn("possible research tag", out)
        self.assertIn("no alt text: svg #rev-chart", out)
        self.assertEqual(out.count("no alt text:"), 1)
        self.assertNotIn("02550", out)
        self.assertNotIn("here but not in the draft", out)

    def test_multiline_quote_preserved(self):
        draft = self.write(
            "d.md",
            'She said "we may close\nthe shop next month."\n\n'
            '[^1]: Docs. Section "Guests" (billing note).\n'
            '[^2]: Docs. Section "How billing works."\n',
        )
        code, out = self.run_check(
            "a.md",
            'She said "we will close next month."\n\n'
            '1. Docs. Section "Guests" (billing note).\n'
            '2. Docs. Section "How billing works."\n',
            "--draft", draft,
        )
        self.assertEqual(code, 0)
        self.assertIn("we may close the shop next month.", out)
        self.assertNotIn("billing note", out)

    def test_draft_comparison(self):
        draft = self.write("d.md", 'Cost was $1,200 in 2025.[^7] She said "we may close the shop, soon."')
        code, out = self.run_check("a.md", 'Cost was $1200. Up 9%. She said "we will close the shop soon."',
                                   "--draft", draft)
        self.assertEqual(code, 0)
        self.assertIn("in the draft but not here: 2025\n", out)
        self.assertIn("here but not in the draft: 9\n", out)
        self.assertIn("quoted text changed or missing", out)

    def test_unreadable_files(self):
        self.assertEqual(self.run_check("a.pdf", "x")[0], 2)
        self.assertEqual(self.run_check("a.docx", "not a zip")[0], 2)
        bomb = {"word/document.xml": '<!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>'}
        self.assertEqual(self.run_check("b.docx", bomb)[0], 2)


class OfficeChecks(Base):
    def test_docx_split_runs_superscripts_and_alt_text(self):
        body = (f'<w:document {W} {WP}><w:body><w:p><w:r><w:t>Up 4% {{{{ti</w:t></w:r>'
                '<w:r><w:t>tle}}</w:t></w:r><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                '<w:t>12</w:t></w:r></w:p><w:p><w:r><w:drawing><wp:inline>'
                '<wp:docPr id="1" name="Chart 1"/></wp:inline></w:drawing></w:r></w:p>'
                '</w:body></w:document>')
        draft = self.write("d.md", "Up 4%")
        code, out = self.run_check("a.docx", {"word/document.xml": body}, "--draft", draft)
        self.assertEqual(code, 1)
        self.assertIn("placeholder: Up 4% {{title}}", out)
        self.assertIn("no alt text: Chart 1", out)
        self.assertNotIn("here but not in the draft", out)

    def test_pptx_notes_links_and_alt_text(self):
        def pic(attrs, extra=""):
            return (f'<p:pic><p:nvPicPr><p:cNvPr id="2" {attrs}>{extra}</p:cNvPr></p:nvPicPr></p:pic>')
        decorative = '<d:decorative xmlns:d="urn:x" val="1"/>'
        parts = {
            "ppt/slides/slide1.xml": f'<p:sld {P} {A}>' + pic('name="Logo" descr="Acme logo"')
            + pic('name="Line"', decorative) + pic('name="Plot"') + "</p:sld>",
            "ppt/notesSlides/notesSlide1.xml":
                f'<p:notes {P} {A}><a:p><a:r><a:t>Click to add text</a:t></a:r></a:p></p:notes>',
            "ppt/slides/_rels/slide1.xml.rels":
                '<Relationships><Relationship Target="https://x.com/?a=1&amp;utm_source=b" '
                'TargetMode="External"/></Relationships>',
        }
        code, out = self.run_check("a.pptx", parts)
        self.assertEqual(code, 1)
        self.assertIn("placeholder", out)
        self.assertIn("utm_", out)
        self.assertIn("no alt text: Plot", out)
        self.assertNotIn("Logo", out)
        self.assertNotIn("Line", out)

    def test_pptx_decimal_baseline_and_charts(self):
        draft = self.write("d.md", "Revenue grew 42% in 2025.")
        parts = {
            "ppt/slides/slide1.xml": (
                f'<p:sld {P} {A}><a:p><a:r><a:t>Revenue grew in 2025.</a:t></a:r>'
                '<a:r><a:rPr baseline="30.5%"/><a:t>1</a:t></a:r></a:p></p:sld>'
            ),
            "ppt/charts/chart1.xml": (
                '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
                f'{A}><c:chart><c:title><c:tx><c:rich><a:p><a:r><a:t>TODO chart title</a:t></a:r></a:p>'
                '</c:rich></c:tx></c:title><c:plotArea><c:barChart><c:ser><c:val><c:numRef>'
                '<c:numCache><c:pt idx="0"><c:v>42</c:v></c:pt></c:numCache></c:numRef></c:val>'
                '</c:ser></c:barChart></c:plotArea></c:chart></c:chartSpace>'
            ),
        }
        code, out = self.run_check("a.pptx", parts, "--draft", draft)
        self.assertEqual(code, 1)
        self.assertIn("FAIL placeholder", out)
        self.assertNotIn("in the draft but not here", out)
        self.assertNotIn("here but not in the draft", out)

    def test_docx_nested_textbox_not_duplicated(self):
        body = (
            f'<w:document {W}><w:body><w:p><w:r><w:t>Outer </w:t></w:r>'
            '<w:r><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox>'
            '<w:txbxContent><w:p><w:r><w:t>TODO \u2014 inner</w:t></w:r></w:p></w:txbxContent>'
            '</v:textbox></v:shape></w:pict></w:r></w:p></w:body></w:document>'
        )
        code, out = self.run_check("a.docx", {"word/document.xml": body})
        self.assertEqual(code, 1)
        self.assertEqual(out.count("FAIL placeholder"), 1)
        self.assertIn("WARN 1 em dash(es)", out)


if __name__ == "__main__":
    unittest.main()
