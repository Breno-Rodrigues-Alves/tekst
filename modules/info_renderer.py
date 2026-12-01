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

"""Module 18 - Native GNU Info (.info) renderer.

Builds valid GNU Info files from the Tekst AST, 100% in pure Python
(standard library only).  Produced files can be opened directly with
``info ./saida.info`` on any Linux/Unix system.

The output follows the classic Info node/menu structure:

    This is <file>.info, produced by Tekst 1.0 from <file>.tkst.\x1f
    \x1f
    File: <file>.info,  Node: Top,  Next: <nxt>,  Prev: <prv>,  Up: (dir)

    <title>
    ***
    <content>

    * Menu:
    * Section::   description

    \x1f
    File: <file>.info,  Node: Section,  Next: ...,  Prev: Top,  Up: Top
    ...

    ^_
    Tag Table:
    Node: Top\x7f<offset>
    Node: Section\x7f<offset>
    ^_
    End Tag Table
"""

import os
import re
from typing import List, Optional, Tuple

# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

_SEP = "\x1f"  # Info node separator (Ctrl-_)


def _slugify(text: str) -> str:
    """Turn a heading text into a valid Info node name."""
    name = re.sub(r"[^A-Za-z0-9]+", "-", text.strip()).strip("-")
    if not name:
        name = "Section"
    # Info node names are limited in practice; keep it short but unique.
    return name[:40]


def _escape_info_text(text: str) -> str:
    """Escape characters that have special meaning in Info plain text."""
    # In plain Info text, asterisks at line start and colons after *Note
    # are special; we simply escape leading asterisks and colons here.
    text = text.replace("\\", "\\\\")
    return text


def _inline_to_info(parts) -> str:
    """Convert inline parser parts into Info plain text."""
    out: List[str] = []
    for kind, value, extra in parts:
        if kind == "text":
            out.append(_escape_info_text(value))
        elif kind == "bold":
            out.append("*%s*" % _escape_info_text(value))
        elif kind == "italic":
            out.append("_%s_" % _escape_info_text(value))
        elif kind == "code":
            out.append("'%s'" % _escape_info_text(value))
        elif kind == "kbd":
            out.append("`%s'" % _escape_info_text(value))
        elif kind == "var":
            out.append(value.upper())
        elif kind == "link":
            url = extra or ""
            if url.startswith("#"):
                out.append("*Note %s::" % _escape_info_text(value))
            else:
                out.append("*Note %s (%s)::" % (_escape_info_text(value), url))
        elif kind == "ref":
            out.append("*Note %s::" % _escape_info_text(value))
        else:
            out.append(_escape_info_text(str(value)))
    return "".join(out)


# --------------------------------------------------------------------------- #
# Node tree
# --------------------------------------------------------------------------- #

class _InfoNode:
    """Represents a single Info node in the output document."""

    def __init__(self, name: str, title: str, level: int,
                 parent: Optional["_InfoNode"] = None):
        self.name = name
        self.title = title
        self.level = level
        self.parent = parent
        self.children: List["_InfoNode"] = []
        self.content_lines: List[str] = []
        self.next_node: Optional["_InfoNode"] = None
        self.prev_node: Optional["_InfoNode"] = None

    @property
    def up_name(self) -> str:
        if self.parent is None:
            return "(dir)"
        return self.parent.name

    def menu_entry(self) -> str:
        """Return a ``* Name:: description`` menu line."""
        desc = self.title
        return "* %s:: %s" % (self.name, desc)


# --------------------------------------------------------------------------- #
# Renderer
# --------------------------------------------------------------------------- #

class InfoRenderer:
    """Converts a Tekst Document into GNU Info format."""

    def __init__(self):
        self.doc_title = "Tekst Document"
        self.source_file = ""
        self.output_file = "output.info"
        self.nodes: List[_InfoNode] = []
        self._by_name: dict = {}

    # ------------------------------------------------------------------ #
    # Tree building
    # ------------------------------------------------------------------ #
    def _build_tree(self, doc) -> None:
        """Walk the AST and build a tree of _InfoNode objects."""
        # Determine document title
        meta_title = doc.metadata.get("title", "")
        self.doc_title = meta_title or "Tekst Document"
        self.source_file = doc.metadata.get("source", "")

        # Stack for tracking the current parent at each heading level
        # Index = heading level, value = current _InfoNode at that level
        level_stack: List[Optional[_InfoNode]] = [None, None, None, None]

        # Create the Top node
        top = _InfoNode("Top", self.doc_title, 0, parent=None)
        self.nodes.append(top)
        self._by_name["Top"] = top

        current_parent = top

        for child in doc.children:
            from .ast_nodes import (
                Heading, Paragraph, Block, List, ListItem,
                DefinitionList, DefinitionItem, Table, Image, CodeBlock,
            )
            if isinstance(child, Heading):
                name = _slugify(child.text)
                # Ensure unique name
                base = name
                counter = 1
                while name in self._by_name:
                    name = "%s-%d" % (base, counter)
                    counter += 1

                node = _InfoNode(name, child.text, child.level, parent=current_parent)
                self.nodes.append(node)
                self._by_name[name] = node

                # Attach to parent
                if child.level == 1:
                    top.children.append(node)
                    current_parent = node
                    level_stack[1] = node
                    # Reset deeper levels
                    for lv in (2, 3):
                        level_stack[lv] = None
                elif child.level == 2:
                    # Find nearest level-1 ancestor
                    parent_node = level_stack[1] or top
                    parent_node.children.append(node)
                    node.parent = parent_node
                    current_parent = node
                    level_stack[2] = node
                    level_stack[3] = None
                elif child.level == 3:
                    parent_node = level_stack[2] or level_stack[1] or top
                    parent_node.children.append(node)
                    node.parent = parent_node
                    level_stack[3] = node

            elif isinstance(child, Paragraph):
                text = self._inline_parts(child.parts)
                if text.strip():
                    current_parent.content_lines.append(text)
                    current_parent.content_lines.append("")
            elif isinstance(child, Block):
                kind = child.kind
                label = {"note": "*Note:*", "warn": "*Warning:*",
                         "quote": "*Quote:*"}.get(kind, "*%s:*" % kind.capitalize())
                current_parent.content_lines.append(label)
                text = self._inline_parts(child.parts)
                if text:
                    current_parent.content_lines.append("  " + text)
                current_parent.content_lines.append("")
            elif isinstance(child, List):
                for item in child.items:
                    marker = "%d." % (child.items.index(item) + 1) if child.ordered else "-"
                    text = self._inline_parts(item.parts)
                    current_parent.content_lines.append("%s %s" % (marker, text))
                current_parent.content_lines.append("")
            elif isinstance(child, DefinitionList):
                for item in child.items:
                    term = self._inline_parts(item.term_parts)
                    desc = self._inline_parts(item.desc_parts)
                    current_parent.content_lines.append("%s" % term)
                    if desc:
                        current_parent.content_lines.append("    %s" % desc)
                current_parent.content_lines.append("")
            elif isinstance(child, Table):
                current_parent.content_lines.extend(
                    self._table_to_info(child)
                )
                current_parent.content_lines.append("")
            elif isinstance(child, Image):
                current_parent.content_lines.append(
                    "[Image: %s]" % child.src
                )
                if child.caption:
                    current_parent.content_lines.append("  %s" % child.caption)
                current_parent.content_lines.append("")
            elif isinstance(child, CodeBlock):
                current_parent.content_lines.append("----")
                for line in (child.code.split("\n") if child.code else [""]):
                    current_parent.content_lines.append("  " + line)
                current_parent.content_lines.append("----")
                current_parent.content_lines.append("")

    # ------------------------------------------------------------------ #
    # Inline helpers
    # ------------------------------------------------------------------ #
    def _inline_parts(self, parts) -> str:
        return _inline_to_info(parts)

    # ------------------------------------------------------------------ #
    # Table to ASCII
    # ------------------------------------------------------------------ #
    def _table_to_info(self, table) -> List[str]:
        """Convert a Table node into aligned ASCII lines."""
        from .ast_nodes import TableRow, TableCell

        all_rows: List[List[Tuple[str, str]]] = []
        if table.header:
            header_cells = []
            for cell in table.header.cells:
                header_cells.append((cell.text, cell.align))
            all_rows.append(header_cells)
        for row in table.rows:
            row_cells = []
            for cell in row.cells:
                row_cells.append((cell.text, cell.align))
            all_rows.append(row_cells)

        if not all_rows:
            return []

        # Compute column widths
        col_count = max(len(r) for r in all_rows)
        col_widths = [0] * col_count
        for row in all_rows:
            for i in range(col_count):
                if i < len(row):
                    cell_text = row[i][0]
                    col_widths[i] = max(col_widths[i], len(cell_text))

        lines: List[str] = []
        for r_idx, row in enumerate(all_rows):
            cells = []
            for i in range(col_count):
                if i < len(row):
                    text, align = row[i]
                    width = col_widths[i]
                    if align == "right":
                        cells.append(text.rjust(width))
                    elif align == "center":
                        cells.append(text.center(width))
                    else:
                        cells.append(text.ljust(width))
                else:
                    cells.append(" " * col_widths[i])
            lines.append(" | ".join(cells))
            # Separator after header
            if r_idx == 0 and table.header:
                lines.append("-+-".join("-" * w for w in col_widths))
        return lines

    # ------------------------------------------------------------------ #
    # Serialization
    # ------------------------------------------------------------------ #
    def _set_links(self) -> None:
        """Set Next/Prev pointers in document order among all nodes."""
        for i, node in enumerate(self.nodes):
            if i + 1 < len(self.nodes):
                node.next_node = self.nodes[i + 1]
            if i > 0:
                node.prev_node = self.nodes[i - 1]

    def _node_header(self, node: _InfoNode) -> str:
        nxt = node.next_node.name if node.next_node else "Top"
        prv = node.prev_node.name if node.prev_node else "Top"
        up = node.up_name
        return ("File: %s,  Node: %s,  Next: %s,  Prev: %s,  Up: %s" %
                (self.output_file, node.name, nxt, prv, up))

    def _underline(self, title: str, level: int) -> str:
        if level == 1:
            return "*" * len(title)
        elif level == 2:
            return "=" * len(title)
        else:
            return "-" * len(title)

    def render(self, doc, output_path: str) -> int:
        """Render the document to a GNU Info file. Returns byte count."""
        self.output_file = os.path.basename(output_path)
        self.source_file = getattr(doc, "metadata", {}).get("source", "")

        self.nodes = []
        self._by_name = {}
        self._build_tree(doc)
        self._set_links()

        # Build output as a list of byte strings to track exact offsets
        out_parts: List[bytes] = []

        # Header line
        header = "This is %s, produced by Tekst 1.0 from %s." % (
            self.output_file, self.source_file)
        out_parts.append(header.encode("utf-8"))
        out_parts.append(_SEP.encode("utf-8"))
        out_parts.append(b"\n")

        # Tag table offset tracking
        tag_entries: List[Tuple[str, int]] = []

        for idx, node in enumerate(self.nodes):
            # Record offset of this node's "Node:" line
            node_start_offset = sum(len(p) for p in out_parts)
            tag_entries.append((node.name, node_start_offset))

            # Node header line
            out_parts.append(self._node_header(node).encode("utf-8"))
            out_parts.append(b"\n")
            out_parts.append(b"\n")

            # Title + underline (only for non-Top nodes; Top uses doc title)
            if node.level > 0:
                out_parts.append(node.title.encode("utf-8"))
                out_parts.append(b"\n")
                out_parts.append(self._underline(node.title, node.level).encode("utf-8"))
                out_parts.append(b"\n")
                out_parts.append(b"\n")

            # Content
            for line in node.content_lines:
                out_parts.append(line.encode("utf-8"))
                out_parts.append(b"\n")

            # Menu (if has children)
            if node.children:
                out_parts.append(b"* Menu:\n")
                for child in node.children:
                    out_parts.append(child.menu_entry().encode("utf-8"))
                    out_parts.append(b"\n")
                out_parts.append(b"\n")

            # Separator between nodes (except after the last)
            if idx < len(self.nodes) - 1:
                out_parts.append(_SEP.encode("utf-8"))
                out_parts.append(b"\n")

        # Tag table
        out_parts.append(_SEP.encode("utf-8"))
        out_parts.append(b"\n")
        out_parts.append(b"Tag Table:\n")
        for name, offset in tag_entries:
            out_parts.append(("Node: %s\x7f%d\n" % (name, offset)).encode("utf-8"))
        out_parts.append(_SEP.encode("utf-8"))
        out_parts.append(b"\n")
        out_parts.append(b"End Tag Table\n")

        payload = b"".join(out_parts)
        with open(output_path, "wb") as f:
            f.write(payload)
        return len(payload)
