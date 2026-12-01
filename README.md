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
* **21-module architecture** — lexer, parser, AST, inline parser, HTML/Markdown/PDF/Texinfo renderers, table of contents generator, validator, themes, watcher, PDF viewer launcher, Info/XML/DocBook/legacy-HTML renderers, and document statistics.
* **8 export targets** — HTML5 with CSS themes (default, dark, academic, terminal), HTML 4.01 Transitional (classic), standard Markdown, native PDF 1.4, GNU Info (`.info` with Tag Table), GNU Texinfo (`.texi`), native XML, and DocBook XML 5.0.
* **Native PDF viewer detection** — `tekst view` detects and opens PDFs in Okular, Evince, Zathura, MuPDF, browsers, and more, with smart priority for dedicated viewers over browsers.
* **CLI toolset** — `build`, `view`, `check`, `stats`, `watch`, `ast`, plus `--version` and `--help`.
* **Editor syntax highlighting** — VS Code, Vim/Neovim, Sublime Text, Zed, GitHub Linguist, and Kate/KWrite via `editors/`.

## Comparison Table (Markdown vs. Texinfo vs. Tekst)

| Feature | Markdown | Texinfo | Tekst |
| :--- | :--- | :--- | :--- |
| Dependencies | External libs common | Heavy toolchain | Pure Python stdlib |
| Grammar | Verbose / fragmented | Verbose / command-heavy | Orthogonal, minimal |
| Closing tags | None | `@end ...` | None |
| Block separators | `---` / `\|---\|---\|` | `@itemize`, `@table` | Single char prefix (`!`, `?`, `@`, `\|`) |
| Indentation matters | No | No | Yes |
| Native `<kbd>` / `<var>` | No | Limited | Yes |
| Image captions | HTML fallback | `@image` verbose | Native `@` syntax |
| Output targets | HTML / PDF / ... | Info / HTML / PDF | HTML5 / HTML 4.01 / Markdown / PDF 1.4 / GNU Info / Texinfo / XML / DocBook |
| Native PDF 1.4 export | No | No | Yes |
| GNU Info with Tag Table | No | Yes | Yes |
| Native PDF viewer (`tekst view`) | No | No | Yes |
| CLI tools | Limited | Limited | `build`, `view`, `check`, `stats`, `watch`, `ast` |
| Editor syntax highlighting | Common | Limited | VS Code, Vim/Neovim, Kate/KWrite |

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

## CLI & Export Targets

```bash
# Build standalone HTML5 (light theme, default)
tekst build file.tkst -o output.html --standalone

# Build HTML5 with a theme and table of contents
tekst build file.tkst -o output.html --standalone --theme academic --toc

# Build standard Markdown
tekst build file.tkst -f md -o output.md

# Build native PDF 1.4
tekst build file.tkst -f pdf -o output.pdf

# Build PDF and open it in a viewer immediately
tekst build file.tkst -f pdf -o output.pdf --open
tekst build file.tkst -f pdf -o output.pdf --open --viewer okular

# Build GNU Texinfo
tekst build file.tkst -f texinfo -o output.texi

# Build GNU Info
tekst build file.tkst -f info -o output.info

# Build native structured XML
tekst build file.tkst -f xml -o output.xml

# Build DocBook 5.0 XML
tekst build file.tkst -f docbook -o output_docbook.xml

# Build legacy HTML (HTML 4.01 Transitional)
tekst build file.tkst -f html-legacy -o output_legacy.html

# Inspect the AST
tekst ast file.tkst

# Validate a document (broken links, missing images, metadata)
tekst check file.tkst

# Show document statistics
tekst stats file.tkst

# Open a PDF in a viewer
tekst view manual.pdf
tekst view manual.pdf --viewer okular
tekst view --list

# Build a .tkst to PDF and open it immediately
tekst view guide.tkst -f pdf -o guide.pdf --viewer zathura

# Watch a file and recompile on save
tekst watch file.tkst -o output.pdf

# Version and help
tekst --version
tekst --help
```

### Export formats summary

| Flag | Output | Description |
| :--- | :--- | :--- |
| `-f html` | HTML5 | Standalone HTML5 with CSS themes |
| `-f html-legacy` | HTML 4.01 | Classic HTML, no CSS, for lynx/w3m/links |
| `-f pdf` | PDF 1.4 | Native PDF, written from scratch |
| `-f info` | GNU Info | `.info` with Tag Table for `info` reader |
| `-f xml` | XML | Native structured Tekst XML |
| `-f docbook` | DocBook 5.0 | Editorial XML standard |
| `-f texinfo` | Texinfo | GNU Texinfo (`.texi`) |
| `-f md` | Markdown | Standard Markdown |

## Editor Support (Syntax Highlighting)

Tekst ships with syntax highlighting definitions for the most popular editors
under the `editors/` directory:

```
editors/
├── vscode/
│   ├── package.json
│   ├── language-configuration.json
│   └── syntaxes/
│       └── tekst.tmLanguage.json
├── vim/
│   ├── ftdetect/
│   │   └── tekst.vim
│   └── syntax/
│       └── tekst.vim
├── kate/
│   └── tekst.xml
└── install_syntax.py
```

### Supported editors

* **VS Code** (and TextMate-compatible: Sublime Text, Zed, GitHub Linguist)
* **Vim / Neovim**
* **Kate / KWrite** (KDE)

### Installation

Run the installer script from the project root:

```bash
python3 editors/install_syntax.py
```

The script detects which editors you have installed (`~/.vscode/extensions`,
`~/.config/nvim`, `~/.vim`, `~/.local/share/org.kde.syntax-highlighting/syntax`)
and copies the syntax files to the right locations.

### Manual installation

* **VS Code:** Copy `editors/vscode/` contents to
  `~/.vscode/extensions/tekst-syntax-highlighting/`
* **Vim/Neovim:** Copy `editors/vim/syntax/tekst.vim` to
  `~/.vim/syntax/` (or `~/.config/nvim/syntax/`) and
  `editors/vim/ftdetect/tekst.vim` to `~/.vim/ftdetect/`
  (or `~/.config/nvim/ftdetect/`)
* **Kate/KWrite:** Copy `editors/kate/tekst.xml` to
  `~/.local/share/org.kde.syntax-highlighting/syntax/`

Restart your editor after installation to see `.tkst` files highlighted.

## Installation (Linux)

```bash
# System-wide install (requires root / sudo)
python3 install.py

# User-local install (no root, ~/.local)
python3 install.py --user

# Complete removal
python3 install.py --uninstall
```

The installer checks for Linux and Python >= 3.10, copies `modules/` to the target
lib directory, compiles optimized bytecode (`.pyc`), and creates the `tekst`
executable in `bin/`.

## Project Structure

```
tekst/
├── install.py                  # Root installer / compiler
├── exemplo.tkst                # Demo file with full syntax
├── README.md                   # This file
├── LICENSE                     # GNU GPLv3 license text
├── docs/                       # 8 technical documents in .tkst
│   ├── 01_getting_started.tkst
│   ├── 02_syntax_guide.tkst
│   ├── 03_semantic_elements.tkst
│   ├── 04_tables_and_media.tkst
│   ├── 05_cli_reference.tkst
│   ├── 06_architecture.tkst
│   ├── 07_migration_guide.tkst
│   └── 08_faq.tkst
├── editors/                    # Syntax highlighting definitions
│   ├── install_syntax.py       # Pure-Python installer (GPLv3)
│   ├── vscode/                 # VS Code / TextMate grammar
│   │   ├── package.json
│   │   ├── language-configuration.json
│   │   └── syntaxes/
│   │       └── tekst.tmLanguage.json
│   ├── vim/                    # Vim / Neovim syntax
│   │   ├── ftdetect/
│   │   │   └── tekst.vim
│   │   └── syntax/
│   │       └── tekst.vim
│   └── kate/                   # Kate / KWrite (KSyntaxHighlighting)
│       └── tekst.xml
└── modules/                    # 21 Python modules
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
    ├── pdf_viewer.py           # [16] PDF viewer discovery & launcher
    ├── info_renderer.py        # [17] GNU Info (.info) renderer
    ├── xml_renderer.py         # [18] Native structured XML (.xml) renderer
    ├── docbook_renderer.py     # [19] DocBook 5.0 (.xml) renderer
    ├── legacy_html_renderer.py # [20] Legacy HTML 4.01 (.html) renderer
    └── stats.py                # [21] Document metrics analyzer
```
