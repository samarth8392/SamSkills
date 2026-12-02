# FNL Markdown HTML Theme

## Provenance

The palette and bundled Roboto/Roboto Mono assets were vendored from `CCBR/quarto-fnl`, `_extensions/fnl-report`, on December 2, 2026. Keep the generated HTML offline: do not add CDN stylesheets, Google Fonts imports, or remote JavaScript.

## Palette

| Token | Hex | Role in generated HTML |
|---|---:|---|
| `--ccbr-teal-dark` | `#10404D` | H1/H2 text, primary headings, dark table gradient stop |
| `--ccbr-teal` | `#2A7386` | Links, H3 text, flowchart lines, secondary table gradient stop |
| `--ccbr-teal-light` | `#348FA6` | Pale backgrounds, table striping, formula panels |
| `--ccbr-lime` | `#82C04D` | H1 underline, H2 left rule, source-node accents |
| `--ccbr-lime-light` | `#CFFDA9` | Header and source-node soft fills |
| `--ccbr-lime-dark` | `#079246` | Inline-code and pill text |
| `--ccbr-almost-black` | `#03191f` | Code-block background |
| `--ccbr-orange` | `#ecba4c` | Reserved warning accent from the FNL report theme |

## Layout Invariants

- Main shell: `width: min(100%, 1480px)`, `margin: 28px auto`, `padding: 0 32px`.
- Article: white surface, 18px radius, 1px FNL pale-teal border.
- Hero: 44px side padding on desktop, title underline uses FNL lime, H1 has no max-width.
- ID-heavy audit tables: `min-width: 1280px` and per-column minimums for patient/tumor/gene/transition/purity/ploidy/allele-CN/status columns.
- Mobile breakpoint: 760px; remove the outer card radius and gutter, and reduce content padding to 22px.

## Assets

- `assets/fnl_report.css` stores the built-in report CSS.
- `assets/fonts/files/*.woff2` stores offline Roboto and Roboto Mono files.
- `scripts/render_fnl_markdown.py` base64-embeds those fonts as `@font-face` data URLs before inlining `fnl_report.css`.
