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

"""Module 7 - Tekst to standard Markdown transpiler.

Converts tables, images, lists and callouts to standard Markdown.
Uses only the Python standard library.
"""

from .inline_parser import render_inline_md


def _render_inline(parts) -> str:
    return render_inline_md(parts)


def _escape_md(text: str) -> str:
    """Escape characters that have special meaning in Markdown."""
    for ch in ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "#", "+", "-", ".", "!"):
        text = text.replace(ch, "\\" + ch)
    return text


def render_document(doc) -> str:
    """Renders the AST into standard Markdown."""
    lines = []

    for node in doc.children:
        lines.extend(_render_node(node))

    return "\n".join(lines).strip() + "\n"


def _render_node(node):
    from .ast_nodes import (
        Heading, Paragraph, Block, List, ListItem,
        DefinitionList, DefinitionItem, Table, Image, CodeBlock,
    )
    out = []

    if isinstance(node, Heading):
        prefix = "#" * node.level
        out.append("%s %s" % (prefix, _render_inline([("text", node.text, None)])))
        out.append("")

    elif isinstance(node, Paragraph):
        out.append(_render_inline(node.parts))
        out.append("")

    elif isinstance(node, Block):
        kind = node.kind
        inner = _render_inline(node.parts)
        if kind == "quote":
            for ln in inner.split("\n"):
                out.append("> " + ln)
        else:
            # note / warn -> blockquote with label
            label = "Note:" if kind == "note" else "Warning:"
            out.append("> **%s** %s" % (label, inner))
        out.append("")

    elif isinstance(node, List):
        for idx, it in enumerate(node.items, start=1):
            marker = "%d." % idx if node.ordered else "-"
            out.append("%s %s" % (marker, _render_inline(it.parts)))
        out.append("")

    elif isinstance(node, DefinitionList):
        for item in node.items:
            out.append("%s" % _render_inline(item.term_parts))
            for ln in _render_inline(item.desc_parts).split("\n"):
                out.append("  " + ln)
            out.append("")

    elif isinstance(node, Table):
        out.append(_render_table_md(node))
        out.append("")

    elif isinstance(node, Image):
        alt = node.caption or node.src
        out.append("![%s](%s)" % (_escape_md(alt), node.src))
        out.append("")

    elif isinstance(node, CodeBlock):
        fence = "```"
        if node.language:
            fence += node.language
        out.append(fence)
        out.append(node.code)
        out.append("```")
        out.append("")

    return out


def _render_table_md(table) -> str:
    def cell_text(cell):
        cell_parts = cell.parts if cell.parts else [("text", cell.text, None)]
        return _render_inline(cell_parts)

    header_cells = [cell_text(c) for c in table.header.cells]
    # Alignment Markdown: :--- (left), ---: (right), :---: (center)
    align_map = {"left": ":---", "right": "---:", "center": ":---:"}
    sep_cells = [align_map.get(c.align, ":---") for c in table.header.cells]

    lines = []
    lines.append("| %s |" % " | ".join(header_cells))
    lines.append("| %s |" % " | ".join(sep_cells))
    for row in table.rows:
        cells = [cell_text(c) for c in row.cells]
        lines.append("| %s |" % " | ".join(cells))
    return "\n".join(lines)
