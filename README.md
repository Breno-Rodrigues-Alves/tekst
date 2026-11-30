# Tekst

**Tekst** is an ultralight markup language (`.tkst`) that joins the visual cleanness of Markdown with the technical semantics of Texinfo, built 100% from scratch in pure Python. It features an orthogonal, low-noise grammar with no closing tags, no verbose commands, and no redundant ASCII separators.

**Author:** Breno Rodrigues Alves  
**License:** GNU General Public License v3.0 (GPLv3) — see `LICENSE`

## License & Authorship

Tekst is copyright (C) 2026 Breno Rodrigues Alves and is licensed under the
GNU General Public License v3.0 (GPLv3). The full license text is included in
the `LICENSE` file at the repository root.

## Key Features

* **Zero external dependencies** — 100% Python standard library; no `lark`, `ply`, `markdown`, or `mistune`.
* **Orthogonal, low-noise grammar** — indentation-based blocks, headerless separator tables, native image captions.
* **Semantic technical elements** — `<kbd>` for keys/shortcuts, `<var>` for variables/parameters, definition lists, callouts (`! note`, `! warn`, `! quote`).
* **Multi-target compilation** — standalone HTML5 with CSS themes (default, dark, academic, terminal), standard Markdown output, native PDF 1.4 export, GNU Texinfo (`.texi`) export, and AST inspection for debugging.
* **16-module architecture** — lexer, parser, AST, inline parser, HTML/Markdown/PDF/Texinfo renderers, table of contents generator, validator, themes, watcher, and document statistics.

## Comparison Table (Markdown vs. Texinfo vs. Tekst)

| Feature | Markdown | Texinfo | Tekst |
| :--- | :--- | :--- | :--- |
| Dependencies | External libs common | Heavy toolchain | Pure Python stdlib |
| Grammar | Verbose / fragmented | Verbose / command-heavy | Orthogonal, minimal |
| Closing tags | None | `@end ...` | None |
| Block separators | `---` / `|---|---|` | `@itemize`, `@table` | Single char prefix (`!`, `?`, `@`, `|`) |
| Indentation matters | No | No | Yes |
| Native `<kbd>` / `<var>` | No | Limited | Yes |
| Image captions | HTML fallback | `@image` verbose | Native `@` syntax |
| Output targets | HTML / PDF / ... | Info / HTML / PDF | HTML5 / Markdown / AST |

## Quick Syntax Cheat Sheet

```tekst
# Metadata (top of file)
: title: My Document
: author: Jane Doe
: version: 1.0

# Headings (= generates anchor ID)
= Main Title          # H1 -> #main-title
== Subtitle           # H2 -> #subtitle
=== Section           # H3 -> #section

# Inline formatting
*bold*                # <b>
/italic/              # <i>
`code`                # <code>
[Ctrl+C]              # <kbd>
<filename>            # <var>
[Visit site](https://example.com)   # external link
[See Installation](#installation)  # internal reference
\*                    # escaped asterisk

# Semantic blocks (! + indentation)
! note
  Informational note with *inline* formatting.

! warn
  Important warning: this changes system files.

! quote
  "Less is more."

# Lists and definitions
- Unordered item
# Ordered item (auto-numbered)
? Term
  Indented definition below.

# Direct tables (first row is header, no separator line)
| Command | Shortcut | Description
| Save    | [Ctrl+S] | Saves the file `<name>`
| Quit    | ^`exit`  | >Ends the session

# Images with optional caption and attributes
@ logo.svg "Logo of the System" {width=300px align=center}

# Code blocks
```python
print("Simple and readable!")
```
```

## Installation (Linux)

```bash
# System-wide install (requires root / sudo)
python3 install.py

# User-local install (no root, ~/.local)
python3 install.py --user

# Complete removal
python3 install.py --uninstall
```

The installer checks for Linux and Python >= 3.10, copies `modules/` to the target lib directory, compiles optimized bytecode (`.pyc`), and creates the `tekst` executable in `bin/`.

## CLI Usage

```bash
# Build standalone HTML5 (light theme, default)
tekst build file.tkst -o output.html --standalone

# Build HTML5 with a theme and table of contents
tekst build file.tkst -o output.html --standalone --theme academic --toc

# Build standard Markdown
tekst build file.tkst -f md -o output.md

# Build native PDF 1.4
tekst build file.tkst -f pdf -o output.pdf

# Build GNU Texinfo
tekst build file.tkst -f texinfo -o output.texi

# Inspect the AST
tekst ast file.tkst

# Validate a document (broken links, missing images, metadata)
tekst check file.tkst

# Show document statistics
tekst stats file.tkst

# Watch a file and recompile on save
tekst watch file.tkst -o output.pdf

# Version and help
tekst --version
tekst --help
```

## Project Structure

```
tekst/
├── install.py                  # Root installer / compiler
├── exemplo.tkst                # Demo file with full syntax
├── README.md                   # This file
├── docs/                       # 8 technical documents in .tkst
│   ├── 01_getting_started.tkst
│   ├── 02_syntax_guide.tkst
│   ├── 03_semantic_elements.tkst
│   ├── 04_tables_and_media.tkst
│   ├── 05_cli_reference.tkst
│   ├── 06_architecture.tkst
│   ├── 07_migration_guide.tkst
│   └── 08_faq.tkst
└── modules/                    # 16 Python modules
    ├── tokens.py               # [01] TokenType (Enum) + line/column tracking
    ├── lexer.py                # [02] Character-by-character scanner
    ├── ast_nodes.py            # [03] AST nodes
    ├── inline_parser.py        # [04] Inline formatting sub-parser
    ├── parser.py               # [05] Recursive descent parser
    ├── html_renderer.py        # [06] HTML5 generator with CSS
    ├── md_renderer.py          # [07] Markdown transpiler
    ├── cli.py                  # [08] CLI entrypoint
    ├── pdf_writer.py           # [09] Native PDF 1.4 binary engine
    ├── pdf_renderer.py         # [10] AST-to-PDF formatter
    ├── toc_generator.py        # [11] Table of Contents generator
    ├── validator.py            # [12] Semantic linter/validator
    ├── texinfo_renderer.py     # [13] Tekst-to-Texinfo transpiler
    ├── html_themes.py          # [14] Embedded CSS themes
    ├── watcher.py              # [15] Watch mode (polling timestamps)
    └── stats.py                # [16] Document metrics analyzer
```
