# Copyright (C) 2026 Breno Rodrigues Alves
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Module 8 - Command line interface, file reading/writing and entrypoint.

Supported commands:
  tekst build arquivo.tkst -o saida.html --standalone
  tekst build arquivo.tkst -f md -o saida.md
  tekst build arquivo.tkst -f pdf -o saida.pdf [--open] [--viewer NAME]
  tekst build arquivo.tkst -f info -o saida.info
  tekst build arquivo.tkst -f xml -o saida.xml
  tekst build arquivo.tkst -f docbook -o saida_docbook.xml
  tekst build arquivo.tkst -f html-legacy -o saida_legacy.html
  tekst build arquivo.tkst -f texinfo -o saida.texi
  tekst build arquivo.tkst -f html --theme academic --toc -o saida.html
  tekst check arquivo.tkst
  tekst stats arquivo.tkst
  tekst watch arquivo.tkst -o saida.pdf [--open] [--viewer NAME]
  tekst view arquivo.pdf [--viewer NAME]
  tekst view arquivo.tkst -f pdf -o saida.pdf [--viewer NAME]
  tekst view --list
  tekst --version
  tekst --help
"""

import argparse
import sys
import os
import tempfile

from .lexer import Lexer
from .parser import Parser
from .html_renderer import render_document
from .md_renderer import render_document as render_markdown
from .texinfo_renderer import render_document as render_texinfo
from .pdf_renderer import PDFRenderer
from .pdf_writer import PDFWriter
from .pdf_viewer import open_pdf, discover_viewers, get_default_viewer, list_viewers
from .info_renderer import InfoRenderer
from .xml_renderer import XmlRenderer
from .docbook_renderer import DocBookRenderer
from .legacy_html_renderer import LegacyHtmlRenderer
from .validator import check_file, report as validator_report
from .stats import analyze_file, format_report as stats_report
from .watcher import watch
from .toc_generator import TOCGenerator
from .html_themes import get_theme


VERSION = "1.0.0"
AUTHOR = "Breno Rodrigues Alves"
LICENSE_NAME = "GNU General Public License v3.0 (GPLv3)"


def _read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write_file(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def _parse_tkst(text: str):
    lexer = Lexer(text)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()


# ---------------------------------------------------------------------- #
# build
# ---------------------------------------------------------------------- #
def cmd_build(args) -> int:
    text = _read_file(args.input)
    doc = _parse_tkst(text)
    title = doc.metadata.get("title", "Tekst")
    fmt = args.format

    if fmt == "md":
        output = render_markdown(doc)
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".md")
        _write_file(out_path, output)
        print("Markdown written to: %s" % out_path)
        return 0

    if fmt == "texinfo":
        output = render_texinfo(doc)
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".texi")
        _write_file(out_path, output)
        print("Texinfo written to: %s" % out_path)
        return 0

    if fmt == "pdf":
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".pdf")
        renderer = PDFRenderer(PDFWriter())
        renderer.render(doc, out_path)
        print("PDF written to: %s" % out_path)
        if getattr(args, "open", False):
            from .pdf_viewer import open_pdf
            open_pdf(out_path, viewer=getattr(args, "viewer", None))
        return 0

    if fmt == "info":
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".info")
        renderer = InfoRenderer()
        renderer.render(doc, out_path)
        print("Info written to: %s" % out_path)
        return 0

    if fmt == "xml":
        out_path = args.output or (args.input.rsplit(".", 1)[0] + ".xml")
        renderer = XmlRenderer()
        renderer.render(doc, out_path)
        print("XML written to: %s" % out_path)
        return 0

    if fmt == "docbook":
        out_path = args.output or (args.input.rsplit(".", 1)[0] + "_docbook.xml")
        renderer = DocBookRenderer()
        renderer.render(doc, out_path)
        print("DocBook written to: %s" % out_path)
        return 0

    if fmt in ("html-legacy", "old-html"):
        out_path = args.output or (args.input.rsplit(".", 1)[0] + "_legacy.html")
        renderer = LegacyHtmlRenderer()
        renderer.render(doc, out_path)
        print("Legacy HTML written to: %s" % out_path)
        return 0

    # HTML (default)
    standalone = getattr(args, "standalone", True)
    theme = getattr(args, "theme", "light")
    toc = getattr(args, "toc", False)
    output = render_document(doc, title=title,
                             standalone=standalone, theme=theme)
    if toc and standalone:
        toc_html = TOCGenerator(doc).html()
        output = output.replace("</body>", toc_html + "</body>")
    out_path = args.output or (args.input.rsplit(".", 1)[0] + ".html")
    _write_file(out_path, output)
    print("HTML written to: %s" % out_path)
    return 0


# ---------------------------------------------------------------------- #
# ast
# ---------------------------------------------------------------------- #
def cmd_ast(args) -> int:
    text = _read_file(args.input)
    doc = _parse_tkst(text)
    print(_ast_to_string(doc))
    return 0


def _ast_to_string(node, indent: int = 0) -> str:
    from .ast_nodes import (
        Document, Heading, Paragraph, Block, List, ListItem,
        DefinitionList, DefinitionItem, Table, TableRow, TableCell,
        Image, CodeBlock,
    )
    pad = "  " * indent
    lines = []

    if isinstance(node, Document):
        lines.append("%sDocument(metadata=%r)" % (pad, node.metadata))
        for child in node.children:
            lines.append(_ast_to_string(child, indent))
    elif isinstance(node, Heading):
        lines.append("%sHeading(level=%d, anchor=%r, text=%r)" % (
            pad, node.level, node.anchor, node.text))
    elif isinstance(node, Paragraph):
        lines.append("%sParagraph(parts=%r)" % (pad, node.parts))
    elif isinstance(node, Block):
        lines.append("%sBlock(kind=%r, parts=%r)" % (pad, node.kind, node.parts))
    elif isinstance(node, List):
        lines.append("%sList(ordered=%s)" % (pad, node.ordered))
        for it in node.items:
            lines.append(_ast_to_string(it, indent + 1))
    elif isinstance(node, ListItem):
        lines.append("%sListItem(ordered=%s, text=%r)" % (pad, node.ordered, node.text))
    elif isinstance(node, DefinitionList):
        lines.append("%sDefinitionList(items=%d)" % (pad, len(node.items)))
        for it in node.items:
            lines.append(_ast_to_string(it, indent + 1))
    elif isinstance(node, DefinitionItem):
        lines.append("%sDefinitionItem(term=%r, desc=%r)" % (pad, node.term, node.description))
    elif isinstance(node, Table):
        lines.append("%sTable(header=%s, rows=%d)" % (
            pad, len(node.header.cells) if node.header else 0, len(node.rows)))
    elif isinstance(node, TableRow):
        lines.append("%sTableRow(cells=%d)" % (pad, len(node.cells)))
    elif isinstance(node, TableCell):
        lines.append("%sTableCell(align=%r, text=%r)" % (pad, node.align, node.text))
    elif isinstance(node, Image):
        lines.append("%sImage(src=%r, caption=%r, width=%r, align=%r)" % (
            pad, node.src, node.caption, node.width, node.align))
    elif isinstance(node, CodeBlock):
        lines.append("%sCodeBlock(language=%r)" % (pad, node.language))
    else:
        lines.append("%s%s" % (pad, type(node).__name__))
    return "\n".join(lines)


# ---------------------------------------------------------------------- #
# version
# ---------------------------------------------------------------------- #
def cmd_version() -> int:
    print("tekst %s" % VERSION)
    print("Author: %s" % AUTHOR)
    print("License: %s" % LICENSE_NAME)
    return 0


# ---------------------------------------------------------------------- #
# check
# ---------------------------------------------------------------------- #
def cmd_check(args) -> int:
    issues = check_file(args.input)
    print(validator_report(issues))
    return 0 if not issues else 1


# ---------------------------------------------------------------------- #
# stats
# ---------------------------------------------------------------------- #
def cmd_stats(args) -> int:
    metrics = analyze_file(args.input)
    print(stats_report(metrics, path=args.input))
    return 0


# ---------------------------------------------------------------------- #
# view
# ---------------------------------------------------------------------- #
def cmd_view(args) -> int:
    from .pdf_viewer import open_pdf, list_viewers

    if getattr(args, "list", False):
        print(list_viewers())
        return 0

    input_path = args.input
    if not input_path:
        print('tekst view: input file required (or use --list).',
              file=sys.stderr)
        return 1
    is_tkst = input_path.lower().endswith('.tkst')

    if is_tkst:
        # Compile to a temporary PDF, then open it.
        text = _read_file(input_path)
        doc = _parse_tkst(text)
        fmt = getattr(args, "format", "pdf") or "pdf"
        if fmt != "pdf":
            print('tekst view: .tkst input requires -f pdf (default).',
                  file=sys.stderr)
            return 1

        out_path = args.output
        if not out_path:
            # Persistent temp PDF in a dedicated subdirectory so any
            # external viewer (including Flatpak/Snap apps and browsers)
            # can read it after the CLI exits without ERR_FILE_NOT_FOUND.
            preview_dir = os.path.join('/tmp', 'tekst-preview')
            os.makedirs(preview_dir, exist_ok=True)
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            out_path = os.path.join(preview_dir, base_name + '.pdf')

        renderer = PDFRenderer(PDFWriter())
        renderer.render(doc, out_path)
        print("PDF written to: %s" % out_path)

        # Persistent file: do NOT remove after opening — external viewers
        # run asynchronously and need the file to remain on disk.
        open_pdf(out_path, viewer=getattr(args, "viewer", None))
        return 0

    # It's a PDF (or any file): open directly.
    return open_pdf(input_path, viewer=getattr(args, "viewer", None))


# ---------------------------------------------------------------------- #
# watch
# ---------------------------------------------------------------------- #
def cmd_watch(args) -> int:
    return watch(args.input, args.output, fmt=args.format,
                 theme=args.theme, standalone=args.standalone,
                 toc=args.toc, open_after_first_build=getattr(args, "open", False),
                 viewer=getattr(args, "viewer", None))


# ---------------------------------------------------------------------- #
# Argument parser
# ---------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tekst",
        description="Tekst - .tkst markup language compiler (GPLv3)",
    )
    parser.add_argument("--version", action="store_true",
                        help="show version, author and license and exit")

    sub = parser.add_subparsers(dest="command")

    # build
    p_build = sub.add_parser("build", help="compile a .tkst file to HTML, legacy HTML, PDF, Info, Texinfo, XML, DocBook, or Markdown")
    p_build.add_argument("input", help="input .tkst file")
    p_build.add_argument("-o", "--output", help="output file")
    p_build.add_argument("-f", "--format", choices=["html", "md", "pdf", "texinfo", "info", "xml", "docbook", "html-legacy", "old-html"],
                         default="html", help="output format (default: html)")
    p_build.add_argument("--standalone", action="store_true", default=True,
                         help="standalone HTML5 with embedded CSS (default)")
    p_build.add_argument("--no-standalone", action="store_false", dest="standalone",
                         help="emit only the HTML body")
    p_build.add_argument("--theme", choices=["default", "dark", "academic", "terminal"],
                         default="light", help="HTML theme (default: light)")
    p_build.add_argument("--toc", action="store_true", default=False,
                         help="include a table of contents (HTML only)")
    p_build.add_argument("--open", action="store_true", default=False,
                         help="open the output PDF in a viewer after building (PDF only)")
    p_build.add_argument("--viewer", help="specific viewer to use with --open")
    p_build.set_defaults(func=cmd_build)

    # ast
    p_ast = sub.add_parser("ast", help="print the AST for inspection")
    p_ast.add_argument("input", help="input .tkst file")
    p_ast.set_defaults(func=cmd_ast)

    # check
    p_check = sub.add_parser("check", help="validate a .tkst document (links, images, metadata)")
    p_check.add_argument("input", help="input .tkst file")
    p_check.set_defaults(func=cmd_check)

    # stats
    p_stats = sub.add_parser("stats", help="show document statistics")
    p_stats.add_argument("input", help="input .tkst file")
    p_stats.set_defaults(func=cmd_stats)

    # watch
    p_watch = sub.add_parser("watch", help="watch a .tkst file and recompile on save")
    p_watch.add_argument("input", help="input .tkst file")
    p_watch.add_argument("-o", "--output", required=True, help="output file")
    p_watch.add_argument("-f", "--format", choices=["html", "md", "pdf", "texinfo"],
                         default="html", help="output format (default: html)")
    p_watch.add_argument("--theme", choices=["default", "dark", "academic", "terminal"],
                         default="light", help="HTML theme (default: light)")
    p_watch.add_argument("--standalone", action="store_true", default=True,
                         help="standalone HTML5 with embedded CSS (default)")
    p_watch.add_argument("--no-standalone", action="store_false", dest="standalone",
                         help="emit only the HTML body")
    p_watch.add_argument("--toc", action="store_true", default=False,
                         help="include a table of contents (HTML only)")
    p_watch.add_argument("--open", action="store_true", default=False,
                         help="open the output PDF in a viewer after the first successful build (PDF only)")
    p_watch.add_argument("--viewer", help="specific viewer to use with --open")
    p_watch.set_defaults(func=cmd_watch)

    # view
    p_view = sub.add_parser("view", help="open a PDF (or compile .tkst to PDF and open it)")
    p_view.add_argument("input", nargs='?', help="input PDF or .tkst file")
    p_view.add_argument("-o", "--output", help="output PDF path (required when input is .tkst and you want to keep it)")
    p_view.add_argument("-f", "--format", choices=["pdf"],
                        default="pdf", help="output format when compiling .tkst (default: pdf)")
    p_view.add_argument("--viewer", help="specific viewer to use")
    p_view.add_argument("--list", action="store_true", default=False,
                        help="list all detected PDF viewers and exit")
    p_view.set_defaults(func=cmd_view)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if getattr(args, "version", False):
        return cmd_version()

    if not getattr(args, "command", None):
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
