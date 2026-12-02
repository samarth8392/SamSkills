#!/usr/bin/env python3
"""Render the MHC Hammer Markdown audit as a self-contained HTML report."""

from __future__ import annotations

import argparse
import base64
import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
THEME_CSS = ASSETS / "fnl_report.css"
FONT_DIR = ASSETS / "fonts" / "files"
FONT_SPECS = [
    ("Roboto", "300", "italic", "roboto-latin-300-italic.woff2"),
    ("Roboto", "300", "normal", "roboto-latin-300-normal.woff2"),
    ("Roboto", "400", "italic", "roboto-latin-400-italic.woff2"),
    ("Roboto", "400", "normal", "roboto-latin-400-normal.woff2"),
    ("Roboto", "500", "italic", "roboto-latin-500-italic.woff2"),
    ("Roboto", "500", "normal", "roboto-latin-500-normal.woff2"),
    ("Roboto", "700", "italic", "roboto-latin-700-italic.woff2"),
    ("Roboto", "700", "normal", "roboto-latin-700-normal.woff2"),
    ("Roboto Mono", "400", "normal", "roboto-mono-latin-400-normal.woff2"),
    ("Roboto Mono", "500", "normal", "roboto-mono-latin-500-normal.woff2"),
]


def slugify(text: str, used: set[str]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
    base = slug
    index = 2
    while slug in used:
        slug = f"{base}-{index}"
        index += 1
    used.add(slug)
    return slug


def render_inline(text: str) -> str:
    """Render the small inline Markdown subset used by the report."""
    pieces: list[str] = []
    last = 0

    def render_text(chunk: str) -> str:
        escaped = html.escape(chunk)

        def image_repl(match: re.Match[str]) -> str:
            alt, src = match.groups()
            return (
                f'<img src="{html.escape(src, quote=True)}" '
                f'alt="{html.escape(alt, quote=True)}" loading="lazy" />'
            )

        def link_repl(match: re.Match[str]) -> str:
            label, url = match.groups()
            return f'<a href="{html.escape(url, quote=True)}">{label}</a>'

        escaped = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image_repl, escaped)
        escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, escaped)
        escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", escaped)
        return escaped

    for match in re.finditer(r"`([^`]+)`", text):
        pieces.append(render_text(text[last : match.start()]))
        pieces.append(f"<code>{html.escape(match.group(1))}</code>")
        last = match.end()
    pieces.append(render_text(text[last:]))
    return "".join(pieces)


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_table_separator(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def table_alignments(line: str) -> list[str | None]:
    alignments: list[str | None] = []
    for cell in split_table_row(line):
        left = cell.startswith(":")
        right = cell.endswith(":")
        if left and right:
            alignments.append("center")
        elif right:
            alignments.append("right")
        elif left:
            alignments.append("left")
        else:
            alignments.append(None)
    return alignments


def render_flowchart_svg() -> str:
    """Inline SVG replacement for the report's Mermaid BAM-to-LOH flowchart."""
    nodes = {
        "pairs": (56, 70, "pairs sample sheet"),
        "bams": (56, 130, "final genome BAMs"),
        "hla": (56, 190, "normal hla_consensus.tsv"),
        "seq": (56, 250, "Sequenza purity / ploidy"),
        "fac": (56, 310, "FACETS purity / ploidy"),
        "src": (56, 370, "Use Sequenza or FACETS"),
        "builder": (360, 210, "Build MHC Hammer inputs"),
        "sheet": (678, 210, "MHC Hammer sample sheet"),
        "check": (86, 490, "Check sample sheet"),
        "pre": (326, 490, "Pull likely HLA reads"),
        "pp": (86, 565, "Tumor purity / ploidy"),
        "refs": (326, 565, "Build patient HLA reference"),
        "align": (556, 565, "Realign HLA reads"),
        "dna": (326, 650, "Count HLA alleles"),
        "detect": (326, 735, "Compute gene metrics"),
        "cn": (86, 820, "CN: purity + ploidy"),
        "ed": (326, 820, "Depth: purity"),
        "aib": (566, 820, "Allelic imbalance"),
        "merge": (326, 905, "Combine metrics"),
        "overview": (326, 990, "Apply QC thresholds"),
        "loh": (326, 1075, "Final LOH answer"),
    }

    def rect(node: str, tone: str = "warm") -> str:
        x, y, label = nodes[node]
        width = 220
        fill = "var(--flow-source-fill)" if tone == "warm" else "var(--flow-step-fill)"
        stroke = "var(--flow-source-stroke)" if tone == "warm" else "var(--flow-step-stroke)"
        return (
            f'<rect x="{x}" y="{y}" width="{width}" height="42" rx="8" '
            f'fill="{fill}" stroke="{stroke}" />'
            f'<text x="{x + width / 2}" y="{y + 26}" text-anchor="middle">'
            f"{html.escape(label)}</text>"
        )

    def arrow(src: str, dst: str) -> str:
        sx, sy, _ = nodes[src]
        dx, dy, _ = nodes[dst]
        return (
            f'<path d="M {sx + 220} {sy + 21} L {dx - 10} {dy + 21}" '
            'fill="none" stroke="var(--flow-line)" stroke-width="2" '
            'marker-end="url(#arrow)" />'
        )

    vertical = [
        ("sheet", "check"),
        ("check", "pre"),
        ("check", "pp"),
        ("pre", "refs"),
        ("refs", "align"),
        ("pp", "dna"),
        ("refs", "dna"),
        ("align", "dna"),
        ("dna", "detect"),
        ("detect", "cn"),
        ("detect", "ed"),
        ("detect", "aib"),
        ("cn", "merge"),
        ("ed", "merge"),
        ("aib", "merge"),
        ("merge", "overview"),
        ("overview", "loh"),
    ]

    paths = [
        arrow("pairs", "builder"),
        arrow("bams", "builder"),
        arrow("hla", "builder"),
        arrow("seq", "builder"),
        arrow("fac", "builder"),
        arrow("src", "builder"),
        arrow("builder", "sheet"),
    ]
    for src, dst in vertical:
        sx, sy, _ = nodes[src]
        dx, dy, _ = nodes[dst]
        paths.append(
            f'<path d="M {sx + 110} {sy + 42} C {sx + 110} {sy + 60}, '
            f'{dx + 110} {dy - 18}, {dx + 110} {dy}" fill="none" '
            'stroke="var(--flow-line)" stroke-width="2" marker-end="url(#arrow)" />'
        )

    source_nodes = "".join(rect(node, "warm") for node in ["pairs", "bams", "hla", "seq", "fac", "src"])
    pipeline_nodes = "".join(
        rect(node, "cool")
        for node in ["check", "pre", "pp", "refs", "align", "dna", "detect", "cn", "ed", "aib", "merge", "overview", "loh"]
    )

    return f"""
<figure class="flowchart" aria-labelledby="flowchart-title" role="img">
  <svg viewBox="0 0 960 1145" xmlns="http://www.w3.org/2000/svg">
    <title id="flowchart-title">BAM to LOH flow through LIBERTY and MHC Hammer</title>
    <defs>
      <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--flow-line)" />
      </marker>
    </defs>
    <rect x="24" y="22" width="902" height="405" rx="14" fill="var(--flow-wrapper-fill)" stroke="var(--flow-source-stroke)" />
    <text x="44" y="48" class="group-title">LIBERTY wrapper</text>
    <rect x="24" y="455" width="902" height="668" rx="14" fill="var(--flow-hammer-fill)" stroke="var(--flow-step-stroke)" />
    <text x="44" y="481" class="group-title">MHC Hammer Nextflow</text>
    {''.join(paths)}
    {source_nodes}
    {rect('builder', 'warm')}{rect('sheet', 'warm')}
    {pipeline_nodes}
  </svg>
</figure>
"""


def render_formula(code: str) -> str:
    stripped = code.strip()

    if stripped.startswith("\\mathrm{BAF}"):
        return """
<div class="formula" role="math" aria-label="BAF equals allele A tumor depth divided by the sum of allele A and allele B tumor depths">
  <math display="block">
    <mtext>BAF</mtext>
    <mo>=</mo>
    <mfrac>
      <msub><mi>D</mi><mrow><mi>A</mi><mo>,</mo><mtext>tumor</mtext></mrow></msub>
      <mrow>
        <msub><mi>D</mi><mrow><mi>A</mi><mo>,</mo><mtext>tumor</mtext></mrow></msub>
        <mo>+</mo>
        <msub><mi>D</mi><mrow><mi>B</mi><mo>,</mo><mtext>tumor</mtext></mrow></msub>
      </mrow>
    </mfrac>
  </math>
</div>
"""

    if stripped.startswith("\\log R"):
        return """
<div class="formula" role="math" aria-label="log R equals log base 2 of the tumor to germline depth ratio times the germline to tumor library-size ratio">
  <math display="block">
    <mrow><mi mathvariant="normal">log</mi><mi>R</mi></mrow>
    <mo>=</mo>
    <msub><mi mathvariant="normal">log</mi><mn>2</mn></msub>
    <mo>(</mo>
    <mfrac>
      <mrow>
        <msub><mi>D</mi><mrow><mi>A</mi><mo>,</mo><mtext>tumor</mtext></mrow></msub>
        <mo>+</mo>
        <msub><mi>D</mi><mrow><mi>B</mi><mo>,</mo><mtext>tumor</mtext></mrow></msub>
      </mrow>
      <mrow>
        <msub><mi>D</mi><mrow><mi>A</mi><mo>,</mo><mtext>germline</mtext></mrow></msub>
        <mo>+</mo>
        <msub><mi>D</mi><mrow><mi>B</mi><mo>,</mo><mtext>germline</mtext></mrow></msub>
      </mrow>
    </mfrac>
    <mo>&times;</mo>
    <mfrac>
      <msub><mi>L</mi><mtext>germline</mtext></msub>
      <msub><mi>L</mi><mtext>tumor</mtext></msub>
    </mfrac>
    <mo>)</mo>
  </math>
</div>
"""

    if "T_{mixed}" in stripped:
        return """
<div class="formula formula-stack" role="math" aria-label="Purity and ploidy copy-number transform">
  <math display="block">
    <msub><mi>T</mi><mtext>mixed</mtext></msub>
    <mo>=</mo>
    <mrow><mo>(</mo><mn>1</mn><mo>-</mo><mi>p</mi><mo>)</mo></mrow>
    <mo>&times;</mo>
    <mn>2</mn>
    <mo>+</mo>
    <mi>p</mi>
    <mo>&times;</mo>
    <mi>P</mi>
  </math>
  <math display="block">
    <msub><mi>n</mi><mi>A</mi></msub>
    <mo>=</mo>
    <mfrac>
      <mrow>
        <mi>p</mi>
        <mo>-</mo>
        <mn>1</mn>
        <mo>+</mo>
        <mtext>BAF</mtext>
        <mo>&times;</mo>
        <msup><mn>2</mn><mrow><mi mathvariant="normal">log</mi><mi>R</mi></mrow></msup>
        <mo>&times;</mo>
        <msub><mi>T</mi><mtext>mixed</mtext></msub>
      </mrow>
      <mi>p</mi>
    </mfrac>
  </math>
  <math display="block">
    <msub><mi>n</mi><mi>B</mi></msub>
    <mo>=</mo>
    <mfrac>
      <mrow>
        <mi>p</mi>
        <mo>-</mo>
        <mn>1</mn>
        <mo>-</mo>
        <mrow><mo>(</mo><mtext>BAF</mtext><mo>-</mo><mn>1</mn><mo>)</mo></mrow>
        <mo>&times;</mo>
        <msup><mn>2</mn><mrow><mi mathvariant="normal">log</mi><mi>R</mi></mrow></msup>
        <mo>&times;</mo>
        <msub><mi>T</mi><mtext>mixed</mtext></msub>
      </mrow>
      <mi>p</mi>
    </mfrac>
  </math>
</div>
"""

    if stripped.startswith("E_A"):
        return """
<div class="formula" role="math" aria-label="Expected depth equals germline depth times tumor to germline library-size ratio times purity">
  <math display="block">
    <msub><mi>E</mi><mi>A</mi></msub>
    <mo>=</mo>
    <msub><mi>D</mi><mrow><mi>A</mi><mo>,</mo><mtext>germline</mtext></mrow></msub>
    <mo>&times;</mo>
    <mfrac>
      <msub><mi>L</mi><mtext>tumor</mtext></msub>
      <msub><mi>L</mi><mtext>germline</mtext></msub>
    </mfrac>
    <mo>&times;</mo>
    <mi>p</mi>
  </math>
</div>
"""

    if stripped.startswith("\\mathrm{LOH}"):
        return """
<div class="formula" role="math" aria-label="MHC Hammer LOH rule">
  <math display="block">
    <msub><mtext>LOH</mtext><mi>g</mi></msub>
    <mo>=</mo>
    <msub><mtext>eligible</mtext><mi>g</mi></msub>
    <mo>&#x2227;</mo>
    <msub><mi>p</mi><mrow><mtext>Wilcoxon</mtext><mo>,</mo><mi>g</mi></mrow></msub>
    <mo>&lt;</mo>
    <mn>0.01</mn>
    <mo>&#x2227;</mo>
    <mrow>
      <mi mathvariant="normal">min</mi>
      <mo>(</mo>
      <msub><mi>n</mi><mrow><mi>A</mi><mo>,</mo><mi>g</mi></mrow></msub>
      <mo>,</mo>
      <msub><mi>n</mi><mrow><mi>B</mi><mo>,</mo><mi>g</mi></mrow></msub>
      <mo>)</mo>
    </mrow>
    <mo>&lt;</mo>
    <mn>0.5</mn>
  </math>
</div>
"""

    return f'<div class="formula"><pre>{html.escape(stripped)}</pre></div>'


def render_code(code: str, language: str) -> str:
    if language == "mermaid":
        return render_flowchart_svg()
    if language in {"latex", "tex", "math"}:
        return render_formula(code)
    class_name = f' class="language-{html.escape(language, quote=True)}"' if language else ""
    return f"<pre><code{class_name}>{html.escape(code.rstrip())}</code></pre>"


def render_markdown(markdown: str) -> tuple[str, list[tuple[int, str, str]], str]:
    lines = markdown.splitlines()
    output: list[str] = []
    headings: list[tuple[int, str, str]] = []
    used_slugs: set[str] = set()
    paragraph: list[str] = []
    i = 0
    title = "FNL Report"

    def flush_paragraph() -> None:
        if paragraph:
            output.append(f"<p>{render_inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_paragraph()
            i += 1
            continue

        if stripped.startswith("```"):
            flush_paragraph()
            language = stripped.strip("`").strip().lower()
            i += 1
            code_lines: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            output.append(render_code("\n".join(code_lines), language))
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            raw_text = heading.group(2).strip()
            anchor = slugify(re.sub(r"`([^`]+)`", r"\1", raw_text), used_slugs)
            if level == 1:
                title = raw_text
                i += 1
                continue
            if level in {2, 3}:
                headings.append((level, raw_text, anchor))
            output.append(f'<h{level} id="{anchor}">{render_inline(raw_text)}</h{level}>')
            i += 1
            continue

        if (
            "|" in line
            and i + 1 < len(lines)
            and "|" in lines[i + 1]
            and is_table_separator(lines[i + 1])
        ):
            flush_paragraph()
            headers = split_table_row(line)
            aligns = table_alignments(lines[i + 1])
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1

            normalized_headers = [header.strip().lower() for header in headers]
            table_classes = ["table-wrap"]
            if (
                len(normalized_headers) >= 3
                and normalized_headers[0] == "patient"
                and normalized_headers[1] == "tumor"
                and normalized_headers[2] in {"gene", "hla gene"}
            ):
                table_classes.append("table-wrap-ids")

            output.append(f'<div class="{" ".join(table_classes)}"><table>')
            output.append("<thead><tr>")
            for index, header in enumerate(headers):
                style = f' style="text-align:{aligns[index]}"' if index < len(aligns) and aligns[index] else ""
                output.append(f"<th{style}>{render_inline(header)}</th>")
            output.append("</tr></thead><tbody>")
            for row in rows:
                output.append("<tr>")
                for index, cell in enumerate(row):
                    style = f' style="text-align:{aligns[index]}"' if index < len(aligns) and aligns[index] else ""
                    output.append(f"<td{style}>{render_inline(cell)}</td>")
                output.append("</tr>")
            output.append("</tbody></table></div>")
            continue

        if stripped.startswith(">"):
            flush_paragraph()
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            output.append(f"<blockquote>{render_inline(' '.join(quote_lines))}</blockquote>")
            continue

        unordered = re.match(r"^\s*[-*+]\s+(.+)$", line)
        if unordered:
            flush_paragraph()
            items: list[str] = []
            while i < len(lines):
                match = re.match(r"^\s*[-*+]\s+(.+)$", lines[i])
                if not match:
                    break
                items.append(f"<li>{render_inline(match.group(1).strip())}</li>")
                i += 1
            output.append(f"<ul>{''.join(items)}</ul>")
            continue

        ordered = re.match(r"^\s*(\d+)\.\s+(.+)$", line)
        if ordered:
            flush_paragraph()
            start = ordered.group(1)
            output.append(f'<ol start="{start}"><li>{render_inline(ordered.group(2).strip())}</li></ol>')
            i += 1
            continue

        if re.fullmatch(r"[-*_]{3,}", stripped):
            flush_paragraph()
            output.append("<hr />")
            i += 1
            continue

        paragraph.append(stripped)
        i += 1

    flush_paragraph()
    return "\n".join(output), headings, title



def embed_font_faces() -> str:
    rules: list[str] = []
    for family, weight, style, filename in FONT_SPECS:
        data = base64.b64encode((FONT_DIR / filename).read_bytes()).decode("ascii")
        rules.append("\n".join([
            "@font-face {",
            f"  font-family: \"{family}\";",
            f"  font-style: {style};",
            f"  font-weight: {weight};",
            "  font-display: swap;",
            f"  src: url(\"data:font/woff2;base64,{data}\") format(\"woff2\");",
            "}",
        ]))
    return "\n\n".join(rules)


def load_style() -> str:
    return f"{embed_font_faces()}\n\n{THEME_CSS.read_text(encoding='utf-8')}"


def render_markdown_document(markdown: str) -> str:
    body, headings, title = render_markdown(markdown)
    return (
        HTML_TEMPLATE
        .replace("__TITLE__", html.escape(title, quote=True))
        .replace("__TITLE_HTML__", render_inline(title))
        .replace("__STYLE__", load_style())
        .replace("__TOC__", render_toc(headings))
        .replace("__BODY__", body)
    )


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>__TITLE__</title>
  <style>
__STYLE__
  </style>
</head>
<body>
  <main>
    <article>
      <div class="hero">
        <h1>__TITLE_HTML__</h1>
      </div>
      <div class="content">
__TOC__
__BODY__
      </div>
    </article>
  </main>
</body>
</html>
"""



def render_toc(headings: list[tuple[int, str, str]]) -> str:
    links = []
    for level, text, anchor in headings:
        if level == 2:
            links.append(f'<a href="#{anchor}">{html.escape(text)}</a>')
    if not links:
        return ""
    return f'<nav class="toc" aria-label="Table of contents"><h2>Contents</h2>{"".join(links)}</nav>'



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render Markdown as a self-contained FNL-styled HTML report.")
    parser.add_argument("markdown", type=Path, help="Input Markdown file")
    parser.add_argument("-o", "--output", type=Path, help="Output HTML file; defaults to <input>.html")
    args = parser.parse_args(argv)

    source = args.markdown
    output = args.output or source.with_suffix(".html")
    output.write_text(render_markdown_document(source.read_text(encoding="utf-8")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
