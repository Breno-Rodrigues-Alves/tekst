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

"""Module 10 - Renderer that converts the Tekst AST into formatted PDF pages.

Uses the low-level PDF 1.4 engine in pdf_writer.py. Renders headings,
paragraphs, semantic callouts, definition lists, tables, images placeholders,
and monospaced code blocks with automatic word-wrapping and A4 pagination.
"""

from .ast_nodes import (
    Document, Heading, Paragraph, Block, List, ListItem,
    DefinitionList, DefinitionItem, Table, TableRow, TableCell,
    Image, CodeBlock,
)
from .inline_parser import parse_inline
from .pdf_writer import PDFWriter, A4_WIDTH, A4_HEIGHT

# Approximate character widths (1/1000 of em) for Helvetica winansi.
# Used for word-wrapping estimation. Missing characters fall back to 0.5 em.
_HELVETICA_WIDTHS = {
    ' ': 278, '!': 278, '"': 355, '#': 556, '%': 889, '&': 667,
    "'": 222, '(': 333, ')': 333, '*': 556, '+': 584, ',': 278,
    '-': 333, '.': 333, '/': 278, '0': 556, '1': 556, '2': 556,
    '3': 556, '4': 556, '5': 556, '6': 556, '7': 556, '8': 556,
    '9': 556, ':': 278, ';': 278, '<': 584, '=': 584, '>': 584,
    '?': 556, '@': 1015, 'A': 722, 'B': 667, 'C': 722, 'D': 722,
    'E': 667, 'F': 611, 'G': 778, 'H': 722, 'I': 278, 'J': 556,
    'K': 722, 'L': 611, 'M': 833, 'N': 722, 'O': 778, 'P': 667,
    'Q': 778, 'R': 722, 'S': 667, 'T': 722, 'U': 722, 'V': 722,
    'W': 1000, 'X': 722, 'Y': 722, 'Z': 722, '[': 333, '\\': 333,
    ']': 333, '^': 584, '_': 556, '`': 333, 'a': 556, 'b': 556,
    'c': 500, 'd': 556, 'e': 556, 'f': 278, 'g': 556, 'h': 556,
    'i': 222, 'j': 222, 'k': 500, 'l': 222, 'm': 833, 'n': 556,
    'o': 556, 'p': 556, 'q': 556, 'r': 333, 's': 500, 't': 278,
    'u': 556, 'v': 556, 'w': 722, 'x': 500, 'y': 556, 'z': 500,
    '{': 556, '|': 556, '}': 556, '~': 556,
}

# Helvetica-Bold widths are slightly wider; we reuse Helvetica widths with
# a small multiplier for estimation purposes.
_BOLD_FACTOR = 1.05
_OBLIQUE_FACTOR = 1.0
_COURIER_WIDTH = 600  # monospace: every char is 0.6 em


def _char_width(ch: str, font: str) -> float:
    if font == 'F4':  # Courier monospace
        return _COURIER_WIDTH
    base = _HELVETICA_WIDTHS.get(ch, 500)
    if font == 'F2':  # Helvetica-Bold
        return base * _BOLD_FACTOR
    if font == 'F3':  # Helvetica-Oblique
        return base * _OBLIQUE_FACTOR
    return base


def _text_width(text: str, font: str, size: float) -> float:
    return sum(_char_width(ch, font) for ch in text) * size / 1000.0


def _wrap_text(text: str, font: str, size: float, max_width: float):
    """Break text into lines that fit within max_width (word wrapping)."""
    words = text.split(' ')
    lines = []
    current = ''
    for word in words:
        candidate = (current + ' ' + word).strip()
        if _text_width(candidate, font, size) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or ['']


def _sanitize_pdf_text(text: str) -> str:
    """Convert common typographic Unicode characters to safe ASCII/Latin-1
    equivalents, then apply a latin-1 replace fallback so that no Unicode
    character (emojis, arrows, ...) can ever raise UnicodeEncodeError when the
    text is encoded to latin-1 for the PDF content stream."""
    replacements = {
        '\u2014': '--',   # — em dash
        '\u2013': '-',    # – en dash
        '\u2018': "'",    # ‘ left single quotation mark
        '\u2019': "'",    # ’ right single quotation mark
        '\u201c': '"',    # “ left double quotation mark
        '\u201d': '"',    # ” right double quotation mark
        '\u2026': '...',  # … horizontal ellipsis
        '\u2022': '*',    # • bullet
        '\u2192': '->',   # → rightwards arrow
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    return text.encode('latin-1', errors='replace').decode('latin-1')


class PDFRenderer:
    def __init__(self, writer: PDFWriter = None):
        self.writer = writer or PDFWriter()
        self.margin = 72.0          # 1 inch (top/side)
        self.margin_bottom = 72.0   # 1 inch (bottom)
        self.content_width = A4_WIDTH - 2 * self.margin
        self.y = A4_HEIGHT - self.margin
        self.page_font = 'F1'
        self.page_size = 11
        self.leading = 14
        self._pending_content = []  # list of (cmd, args) for current page
        self._current_page = None

    # ------------------------------------------------------------------ #
    # Page management
    # ------------------------------------------------------------------ #
    def _new_page(self):
        if self._current_page is not None:
            self._flush_page()
        page_num = self.writer.add_page(A4_WIDTH, A4_HEIGHT)
        self._current_page = page_num
        self.y = A4_HEIGHT - self.margin

    def _flush_page(self):
        if self._current_page is None:
            return
        # Build content stream bytes from pending commands.
        lines = []
        for cmd, args in self._pending_content:
            lines.append(cmd % args)
        content = _sanitize_pdf_text('\n'.join(lines) + '\n').encode('latin-1')
        stream_obj_num = self.writer.stream_obj({}, content)
        self.writer.set_page_content(self._current_page, stream_obj_num)
        self._pending_content = []

    def _emit(self, cmd: str, *args):
        self._pending_content.append((cmd, args))

    def _need_space(self, points: float) -> bool:
        if self.y - points < self.margin:
            return True
        return False

    def _move_down(self, points: float):
        self.y -= points

    # ------------------------------------------------------------------ #
    # Text drawing helpers
    # ------------------------------------------------------------------ #
    def _set_font(self, font: str, size: float):
        self._emit('BT /%s %.2f Tf ET', font, size)

    def _show_text(self, x: float, y: float, text: str, font: str, size: float):
        escaped = text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
        self._emit('BT /%s %.2f Tf %.2f %.2f Td (%s) Tj ET',
                   font, size, x, y, escaped)

    def _draw_wrapped(self, text: str, font: str, size: float, leading: float,
                      x: float = None, max_width: float = None):
        x = x if x is not None else self.margin
        max_width = max_width if max_width is not None else self.content_width
        lines = _wrap_text(text, font, size, max_width)
        for line in lines:
            if self._need_space(size + 2):
                self._new_page()
            self._show_text(x, self.y, line, font, size)
            self._move_down(leading)

    # ------------------------------------------------------------------ #
    # Main render entry point
    # ------------------------------------------------------------------ #
    def render(self, doc: Document, output_path: str) -> int:
        self._new_page()
        self._set_font(self.page_font, self.page_size)

        for node in doc.children:
            self._render_node(node)

        if self._current_page is not None:
            self._flush_page()

        return self.writer.write(output_path)

    # ------------------------------------------------------------------ #
    # Node renderers
    # ------------------------------------------------------------------ #
    def _render_node(self, node):
        from .ast_nodes import (
            Heading, Paragraph, Block, List, ListItem,
            DefinitionList, DefinitionItem, Table, Image, CodeBlock,
        )
        if isinstance(node, Heading):
            self._render_heading(node)
        elif isinstance(node, Paragraph):
            self._render_paragraph(node)
        elif isinstance(node, Block):
            self._render_block(node)
        elif isinstance(node, List):
            self._render_list(node)
        elif isinstance(node, DefinitionList):
            self._render_definition_list(node)
        elif isinstance(node, Table):
            self._render_table(node)
        elif isinstance(node, Image):
            self._render_image(node)
        elif isinstance(node, CodeBlock):
            self._render_code_block(node)

    def _inline_parts(self, parts):
        """Flatten inline parts into plain text for PDF rendering."""
        out = []
        for kind, value, _extra in parts:
            if kind == 'text':
                out.append(value)
            elif kind == 'bold':
                out.append(value)
            elif kind == 'italic':
                out.append(value)
            elif kind == 'code':
                out.append(value)
            elif kind == 'kbd':
                out.append('[%s]' % value)
            elif kind == 'var':
                out.append('<%s>' % value)
            elif kind == 'link':
                out.append('%s (%s)' % (value, _extra or ''))
            elif kind == 'ref':
                out.append('%s (#%s)' % (value, _extra or ''))
        return ''.join(out)

    def _render_heading(self, node: Heading):
        size_map = {1: 18, 2: 15, 3: 12.5}
        font = 'F2'
        size = size_map.get(node.level, 12)
        space_before = 18 if node.level == 1 else 14
        if self._need_space(space_before + size + 6):
            self._new_page()
        self._move_down(space_before)
        self._show_text(self.margin, self.y, node.text, font, size)
        self._move_down(size + 6)

    def _render_paragraph(self, node: Paragraph):
        text = self._inline_parts(node.parts)
        if not text.strip():
            return
        self._draw_wrapped(text, self.page_font, self.page_size, self.leading)
        self._move_down(4)

    def _render_block(self, node: Block):
        kind = node.kind
        text = self._inline_parts(node.parts)
        label = {'note': 'Note:', 'warn': 'Warning:', 'quote': 'Quote:'}.get(
            kind, kind.capitalize() + ':')
        block_font = 'F1'
        block_size = self.page_size
        # Reserve space: label + wrapped text
        est_lines = max(1, len(_wrap_text(text, block_font, block_size,
                                          self.content_width - 40)))
        needed = 14 + est_lines * self.leading + 10 + 6  # +6 top padding
        if self._need_space(needed):
            self._new_page()
        self._move_down(6)  # top padding inside the block

        # Left border bar
        bar_x = self.margin - 10
        bar_y_top = self.y
        bar_y_bottom = self.y - needed + 6
        self._emit('%.2f %.2f %.2f %.2f re S', bar_x, bar_y_bottom, 6, needed)

        # Label
        self._show_text(self.margin + 6, self.y - 10, label, 'F2', block_size)
        # Body text indented
        text_x = self.margin + 6
        text_y = self.y - 10 - self.leading
        saved_y = self.y
        self.y = text_y
        self._draw_wrapped(text, block_font, block_size, self.leading,
                           x=text_x, max_width=self.content_width - 40)
        self.y = saved_y - needed
        self._move_down(6)

    def _render_list(self, node: List):
        marker = '%d.' if node.ordered else '-'
        for idx, item in enumerate(node.items, start=1):
            text = self._inline_parts(item.parts)
            label = (marker % idx) if node.ordered else marker
            if self._need_space(self.leading + 6):
                self._new_page()
            # Marker bullet at left margin
            self._show_text(self.margin, self.y, label, 'F1', self.page_size)
            # Item text indented +14pt
            self._draw_wrapped(text, self.page_font, self.page_size,
                               self.leading, x=self.margin + 14,
                               max_width=self.content_width - 14)
            # Decrement y after each item so they never share a line
            self._move_down(self.leading + 2)

    def _render_definition_list(self, node: DefinitionList):
        for item in node.items:
            term = self._inline_parts(item.term_parts)
            desc = self._inline_parts(item.desc_parts)
            if self._need_space(self.leading + 6):
                self._new_page()
            self._show_text(self.margin, self.y, term, 'F2', self.page_size)
            self._move_down(self.leading)
            if desc:
                self._draw_wrapped(desc, self.page_font, self.page_size,
                                   self.leading, x=self.margin + 20,
                                   max_width=self.content_width - 20)
                self._move_down(4)

    def _render_table(self, node: Table):
        # Estimate rows and header
        header_cells = node.header.cells if node.header else []
        all_rows = [header_cells] + [row.cells for row in node.rows]
        col_count = len(header_cells) if header_cells else 0
        if col_count == 0:
            return
        col_width = self.content_width / col_count
        row_height = 16
        header_height = 18

        needed = header_height + len(all_rows[1:]) * row_height + 10
        if self._need_space(needed):
            self._new_page()

        x = self.margin
        y = self.y

        def draw_table_header(cur_y):
            self._emit('%.2f %.2f %.2f %.2f re S', x, cur_y - header_height,
                       self.content_width, header_height)
            for i, cell in enumerate(header_cells):
                cx = x + i * col_width + 4
                self._show_text(cx, cur_y - 12, cell.text, 'F2', self.page_size)
            return cur_y - header_height

        y = draw_table_header(y)

        # Data rows
        for row in node.rows:
            if y - row_height < self.margin_bottom:
                self._new_page()
                y = self.y
                y = draw_table_header(y)
            for i, cell in enumerate(row.cells):
                cx = x + i * col_width + 4
                text = self._inline_parts(cell.parts) or cell.text
                self._show_text(cx, y - 12, text, 'F1', self.page_size)
            y -= row_height
            self._emit('%.2f %.2f %.2f %.2f re S', x, y, self.content_width, 1)

        self.y = y - 10

    def _render_image(self, node: Image):
        caption = node.caption or node.src
        if self._need_space(40 + self.leading):
            self._new_page()
        # Placeholder box for the image
        box_w = 120
        box_h = 80
        self._emit('%.2f %.2f %.2f %.2f re S', self.margin, self.y - box_h,
                   box_w, box_h)
        self._show_text(self.margin + 4, self.y - box_h - 12,
                        '[Image: %s]' % node.src, 'F3', 9)
        self.y -= box_h + 16
        if caption:
            self._show_text(self.margin, self.y, caption, 'F1', 9)
            self._move_down(self.leading + 4)

    def _render_code_block(self, node: CodeBlock):
        code = node.code
        raw_lines = code.split('\n') if code else ['']
        line_height = 14
        font_size = 9
        padding = 8
        # Wrap code lines to fit within content width
        wrapped_lines = []
        for line in raw_lines:
            wrapped = _wrap_text(line, 'F4', font_size, self.content_width)
            wrapped_lines.extend(wrapped)
        box_height = len(wrapped_lines) * line_height + (2 * padding)
        x = self.margin - 4
        width = self.content_width + 8
        y_top = self.y
        y_bottom = y_top - box_height
        needed = box_height + 10
        if self._need_space(needed):
            self._new_page()
            y_top = self.y
            y_bottom = y_top - box_height
        # Code block background: light gray fill + subtle gray border (q/Q save/restore)
        self._emit('q 0.94 0.94 0.96 rg 0.80 0.80 0.84 RG 0.5 w %.2f %.2f %.2f %.2f re B Q',
                   x, y_bottom, width, box_height)
        # Restore dark text fill color before rendering code lines
        self._emit('0.10 0.10 0.10 rg')
        text_y = y_top - padding - font_size
        for line in wrapped_lines:
            if self._need_space(line_height):
                self._new_page()
                y_top = self.y
                y_bottom = y_top - box_height
                self._emit('q 0.94 0.94 0.96 rg 0.80 0.80 0.84 RG 0.5 w %.2f %.2f %.2f %.2f re B Q',
                           x, y_bottom, width, box_height)
                self._emit('0.10 0.10 0.10 rg')
                text_y = y_top - padding - font_size
            self._show_text(self.margin, text_y, line, 'F4', font_size)
            text_y -= line_height
        self.y = y_bottom - 10
