---
name: md-to-html-fnl
description: Use when converting Markdown files or pasted Markdown into a single offline HTML report styled with the FNL/quarto-fnl teal and lime theme, especially for audit reports that need MathML equations, wide wrapped tables, inline code pills, and the MHC Hammer report layout.
---

# md-to-html-fnl

Render Markdown into one self-contained FNL-styled HTML file. The output inlines CSS and base64-embedded Roboto/Roboto Mono fonts, so it opens offline without fetching GitHub, a CDN, Google Fonts, or a JavaScript framework.

## Use

Run the bundled renderer by default:

```bash
python3 ~/.agents/skills/md-to-html-fnl/scripts/render_fnl_markdown.py report.md
```

Use `-o report.html` when the output name should differ from `<input>.html`.

If Markdown is pasted inline instead of saved, write it to a temporary `.md` file, render it with the same script, and move the generated `.html` to the requested destination.

## Theme Contract

The renderer must preserve the audit report shell that was accepted visually:

- FNL tokens from `quarto-fnl` `fnl-report.scss`: dark teal `#10404D`, teal `#2A7386`, bright teal `#348FA6`, lime `#82C04D`, bright lime `#CFFDA9`, dark green `#079246`.
- Main width `min(100%, 1480px)`, 32px desktop outer gutter, a full-width H1 underline, and the same 760px mobile breakpoint.
- Dark teal table headers, pale teal row striping, wrapped ID-table columns, lime H1/H2 accents, dark code blocks, pale formula panels, and FNL inline-code pills.
- No remote font, CSS, or JS URLs in generated infrastructure.

Read [references/fnl-theme.md](references/fnl-theme.md) before changing colors, dimensions, font embedding, table behavior, or MathML handling.

## Markdown Support

The reference renderer supports the report subset used by `md-to-html-custom` plus the FNL audit additions:

- `#`-`######` headings; the first `#` becomes the hero title.
- Paragraphs, bold, italic, links, images, inline code, fenced code blocks.
- Pipe tables with alignment separators; `patient | tumor | gene` tables automatically get the wide audit wrapper.
- Ordered/unordered lists, blockquotes, horizontal rules.
- Fenced `tex`, `latex`, and `math` blocks. The MHC Hammer audit equations render to MathML; unknown TeX remains visible in a `.formula` panel.

Unsupported Markdown is escaped instead of passed through as raw HTML.

## Files

- `scripts/render_fnl_markdown.py`: dependency-free parser and CLI.
- `assets/fnl_report.css`: exact built-in FNL report CSS.
- `assets/fonts/`: vendored FNL Roboto/Roboto Mono WOFF2 files and OFL license.
- `tests/test_render_fnl_markdown.py`: offline regression tests for palette, dimensions, font embedding, MathML, and wide tables.

## Validate

After edits, run:

```bash
python3 -m unittest discover -s ~/.agents/skills/md-to-html-fnl/tests
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py ~/.agents/skills/md-to-html-fnl
```
