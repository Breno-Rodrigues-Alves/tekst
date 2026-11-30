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

"""Module 5 - Recursive Descent Parser with minimalist grammar.

Consumes tokens from the Lexer (module 2) and builds the AST (module 3),
using the inline sub-parser (module 4) for text formatting.
Uses only the Python standard library.
"""

import re
from html import escape

from .tokens import Token, TokenType
from .ast_nodes import (
    Document, Heading, Paragraph, Block, List, ListItem,
    DefinitionList, DefinitionItem, Table, TableRow, TableCell,
    Image, CodeBlock,
)
from .inline_parser import parse_inline


def slugify(text: str) -> str:
    """Generates an anchor ID from the heading text."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s-]+", "-", text).strip("-")
    return text or "section"


def parse_metadata(raw: str):
    """Extracts (key, value) from ': key: value'."""
    if not raw.startswith(":"):
        return None
    resto = raw[1:]
    if ":" not in resto:
        return None
    chave, _, valor = resto.partition(":")
    return chave.strip(), valor.strip()


def parse_table_cells(line: str):
    """Converts a table row line '| A | B | C' into a list of (text, align).

    Optional cell alignment via prefix (no required space):
      '>' -> right, '^' -> center (per the specification).
    """
    if line.startswith("|"):
        line = line[1:]
    partes = line.split("|")
    # Remove trailing empty cell (trailing '|')
    if partes and partes[-1].strip() == "":
        partes.pop()
    cells = []
    for p in partes:
        celula = p.strip()
        align = "left"
        if celula.startswith(">"):
            align = "right"
            celula = celula[1:].strip()
        elif celula.startswith("^"):
            align = "center"
            celula = celula[1:].strip()
        cells.append((celula, align))
    return cells


def parse_image(text: str) -> Image:
    """Converts '@ path "caption" {width=300px align=center}' into Image."""
    n = len(text)
    i = 0

    while i < n and text[i] == " ":
        i += 1

    # src: until space or quote
    j = i
    while j < n and text[j] not in (' ', '"'):
        j += 1
    src = text[i:j]
    i = j

    caption = ""
    width = None
    align = None

    while i < n and text[i] == " ":
        i += 1
    # Caption between double quotes
    if i < n and text[i] == '"':
        j = i + 1
        while j < n and text[j] != '"':
            j += 1
        caption = text[i + 1:j]
        i = j + 1

    while i < n and text[i] == " ":
        i += 1
    # Optional attributes between braces
    if i < n and text[i] == '{':
        j = i + 1
        while j < n and text[j] != '}':
            j += 1
        if j < n:
            attrs_str = text[i + 1:j]
            for part in attrs_str.split():
                if '=' in part:
                    k, _, v = part.partition('=')
                    if k == 'width':
                        width = v
                    elif k == 'align':
                        align = v
        i = j + 1

    return Image(src=src, caption=caption, width=width, align=align)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    # ------------------------------------------------------------------ #
    # Main entry point
    # ------------------------------------------------------------------ #
    def parse(self) -> Document:
        doc = Document()

        # State of open blocks (one at a time per context type)
        open_block = None      # {'kind','indent','lines'}
        open_table = None      # {'header': TableRow|None, 'rows':[TableRow]}
        open_code = None       # {'language','lines'}
        open_def = None        # {'items':[], 'current': dict|None}
        open_list = None       # {'ordered':bool, 'items':[ListItem]}

        def flush():
            """Closes all open blocks/tables/code/lists/definitions."""
            nonlocal open_block, open_table, open_code, open_def, open_list

            if open_block is not None:
                parts = []
                for ln in open_block["lines"]:
                    parts.extend(parse_inline(ln))
                doc.children.append(Block(kind=open_block["kind"], parts=parts))
                open_block = None

            if open_table is not None:
                header = open_table["header"]
                rows = open_table["rows"]
                doc.children.append(Table(header=header, rows=rows))
                open_table = None

            if open_code is not None:
                doc.children.append(CodeBlock(
                    language=open_code.get("language", ""),
                    code="\n".join(open_code["lines"]),
                ))
                open_code = None

            if open_def is not None:
                if open_def["current"] is not None:
                    self._finalize_def_item(open_def)
                    open_def["current"] = None
                if open_def["items"]:
                    doc.children.append(DefinitionList(items=open_def["items"]))
                open_def = None

            if open_list is not None:
                doc.children.append(List(
                    items=open_list["items"],
                    ordered=open_list["ordered"],
                ))
                open_list = None

        while True:
            tok = self.peek()

            # ------------------------------------------------------------------ #
            # End of file
            # ------------------------------------------------------------------ #
            if tok.type == TokenType.EOF:
                flush()
                break

            # ------------------------------------------------------------------ #
            # Context: open semantic block (! note / ! warn / ! quote)
            # ------------------------------------------------------------------ #
            if open_block is not None:
                if (tok.type == TokenType.PARAGRAPH
                        and tok.indent > open_block["indent"]):
                    open_block["lines"].append(tok.value)
                    self.advance()
                    continue
                flush()
                continue  # reprocess this token outside the block

            # ------------------------------------------------------------------ #
            # Context: open table
            # ------------------------------------------------------------------ #
            if open_table is not None:
                if tok.type == TokenType.TABLE_ROW and tok.indent == 0:
                    cells = parse_table_cells(tok.value)
                    if open_table["header"] is None:
                        open_table["header"] = TableRow(
                            cells=[TableCell(text=t, align=a, parts=parse_inline(t))
                                   for t, a in cells]
                        )
                    else:
                        open_table["rows"].append(TableRow(
                            cells=[TableCell(text=t, align=a, parts=parse_inline(t))
                                   for t, a in cells]
                        ))
                    self.advance()
                    continue
                flush()
                continue

            # ------------------------------------------------------------------ #
            # Context: open code block (```)
            # ------------------------------------------------------------------ #
            if open_code is not None:
                if tok.type == TokenType.CODE_FENCE_OPEN:
                    flush()
                    self.advance()
                    continue
                if tok.type in (TokenType.PARAGRAPH, TokenType.BLANK):
                    open_code["lines"].append(tok.raw)
                    self.advance()
                    continue
                flush()
                continue

            # ------------------------------------------------------------------ #
            # Context: open definition list (? term)
            # ------------------------------------------------------------------ #
            if open_def is not None:
                if (tok.type == TokenType.PARAGRAPH
                        and tok.indent > open_def["current"]["indent"]):
                    open_def["current"]["desc_lines"].append(tok.value)
                    self.advance()
                    continue
                if tok.type == TokenType.DEFINITION_TERM:
                    self._finalize_def_item(open_def)
                    open_def["current"] = {
                        "term": tok.value,
                        "term_parts": parse_inline(tok.value),
                        "desc_lines": [],
                        "indent": tok.indent,
                    }
                    self.advance()
                    continue
                # close definition list and reprocess
                if open_def["current"] is not None:
                    self._finalize_def_item(open_def)
                    open_def["current"] = None
                if open_def["items"]:
                    doc.children.append(DefinitionList(items=open_def["items"]))
                open_def = None
                continue

            # ------------------------------------------------------------------ #
            # Context: open list (- / #)
            # ------------------------------------------------------------------ #
            if open_list is not None:
                if tok.type in (TokenType.LIST_UNORDERED, TokenType.LIST_ORDERED):
                    ordered = tok.type == TokenType.LIST_ORDERED
                    if ordered != open_list["ordered"]:
                        flush()
                        continue
                    open_list["items"].append(ListItem(
                        text=tok.value,
                        parts=parse_inline(tok.value),
                        ordered=ordered,
                    ))
                    self.advance()
                    continue
                flush()
                continue

            # ------------------------------------------------------------------ #
            # Normal context (no open block)
            # ------------------------------------------------------------------ #
            if tok.type == TokenType.METADATA:
                # Metadata only makes sense at the top of the document
                if (not doc.children and open_block is None
                        and open_table is None and open_code is None
                        and open_def is None and open_list is None):
                    kv = parse_metadata(tok.value)
                    if kv is not None:
                        doc.metadata[kv[0]] = kv[1]
                self.advance()
                continue

            if tok.type == TokenType.HEADING:
                flush()
                doc.children.append(Heading(
                    level=tok.level,
                    text=tok.value,
                    anchor=slugify(tok.value),
                ))
                self.advance()
                continue

            if tok.type == TokenType.BLOCK_NOTE:
                flush()
                open_block = {"kind": "note", "indent": tok.indent, "lines": []}
                self.advance()
                continue

            if tok.type == TokenType.BLOCK_WARN:
                flush()
                open_block = {"kind": "warn", "indent": tok.indent, "lines": []}
                self.advance()
                continue

            if tok.type == TokenType.BLOCK_QUOTE:
                flush()
                open_block = {"kind": "quote", "indent": tok.indent, "lines": []}
                self.advance()
                continue

            if tok.type in (TokenType.LIST_UNORDERED, TokenType.LIST_ORDERED):
                flush()
                ordered = tok.type == TokenType.LIST_ORDERED
                open_list = {"ordered": ordered, "items": [
                    ListItem(text=tok.value, parts=parse_inline(tok.value), ordered=ordered)
                ]}
                self.advance()
                continue

            if tok.type == TokenType.DEFINITION_TERM:
                flush()
                open_def = {"items": [], "current": {
                    "term": tok.value,
                    "term_parts": parse_inline(tok.value),
                    "desc_lines": [],
                    "indent": tok.indent,
                }}
                self.advance()
                continue

            if tok.type == TokenType.TABLE_ROW:
                flush()
                open_table = {"header": None, "rows": []}
                cells = parse_table_cells(tok.value)
                open_table["header"] = TableRow(
                    cells=[TableCell(text=t, align=a, parts=parse_inline(t))
                           for t, a in cells]
                )
                self.advance()
                continue

            if tok.type == TokenType.IMAGE:
                flush()
                doc.children.append(parse_image(tok.value))
                self.advance()
                continue

            if tok.type == TokenType.CODE_FENCE_OPEN:
                flush()
                open_code = {"language": tok.value, "lines": []}
                self.advance()
                continue

            if tok.type == TokenType.PARAGRAPH:
                flush()
                # Group contiguous paragraphs into a single paragraph
                lines = [tok.value]
                self.advance()
                while self.peek().type == TokenType.PARAGRAPH:
                    lines.append(self.advance().value)
                parts = []
                for ln in lines:
                    parts.extend(parse_inline(ln))
                doc.children.append(Paragraph(parts=parts))
                continue

            if tok.type == TokenType.BLANK:
                flush()
                self.advance()
                continue

            # Any unhandled token: advance to avoid getting stuck
            self.advance()

        return doc

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _finalize_def_item(self, open_def):
        cur = open_def["current"]
        if cur is None:
            return
        desc = " ".join(cur["desc_lines"])
        desc_parts = []
        for ln in cur["desc_lines"]:
            desc_parts.extend(parse_inline(ln))
        open_def["items"].append(DefinitionItem(
            term=cur["term"],
            term_parts=cur["term_parts"],
            description=desc,
            desc_parts=desc_parts,
        ))
