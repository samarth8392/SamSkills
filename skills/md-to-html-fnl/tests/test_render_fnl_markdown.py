import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RENDERER = ROOT / "scripts" / "render_fnl_markdown.py"


SAMPLE_MARKDOWN = "\n".join([
    "# FNL Audit",
    "",
    "This report uses `inline code`, **bold text**, and [a link](https://example.org).",
    "",
    "```tex",
    r"\mathrm{BAF}_g = \frac{D_{A,tumor}}{D_{A,tumor}+D_{B,tumor}}",
    "```",
    "",
    "| patient | tumor | gene | transition | Sequenza purity / ploidy |",
    "| --- | --- | --- | --- | --- |",
    "| CRPC_525 | SRR6729583 | HLA-A | LOH -> no LOH | 0.24 / 2.7 |",
    "",
    "> The renderer should use the FNL blockquote treatment.",
    "",
    "```mermaid",
    "graph TD",
    "  A --> B",
    "```",
    "",
])


def load_renderer():
    spec = importlib.util.spec_from_file_location("render_fnl_markdown", RENDERER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class RenderFnlMarkdownTests(unittest.TestCase):
    def setUp(self):
        self.renderer = load_renderer()

    def test_render_document_embeds_offline_fnl_theme(self):
        document = self.renderer.render_markdown_document(SAMPLE_MARKDOWN)

        self.assertIn("<!doctype html>", document)
        self.assertIn("--ccbr-teal-dark: #10404D;", document)
        self.assertIn("--ccbr-lime: #82C04D;", document)
        self.assertIn("width: min(100%, 1480px);", document)
        self.assertIn("linear-gradient(135deg, var(--ccbr-teal-dark) 0%, var(--ccbr-teal) 100%)", document)
        self.assertIn("@font-face", document)
        self.assertIn("data:font/woff2;base64,", document)
        self.assertIn('font-family: "Roboto"', document)
        self.assertIn('font-family: "Roboto Mono"', document)
        self.assertNotIn("#b5562e", document)
        self.assertNotIn("#faf7f2", document)
        self.assertNotIn("<link rel=", document)
        self.assertNotIn("@import", document)
        self.assertNotIn("fonts.googleapis", document)

    def test_render_document_preserves_math_and_wide_tables(self):
        document = self.renderer.render_markdown_document(SAMPLE_MARKDOWN)

        self.assertEqual(1, document.count('<math display="block">'))
        self.assertIn('<div class="table-wrap table-wrap-ids"><table>', document)
        self.assertIn('<blockquote>', document)
        self.assertIn('<code>inline code</code>', document)
        self.assertIn("BAM to LOH flow through LIBERTY and MHC Hammer", document)

    def test_cli_writes_default_html_next_to_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "report.md"
            source.write_text(SAMPLE_MARKDOWN, encoding="utf-8")

            result = self.renderer.main([str(source)])

            self.assertEqual(0, result)
            output = source.with_suffix(".html")
            self.assertTrue(output.exists())
            self.assertIn("FNL Audit", output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
