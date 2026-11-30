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

"""Module 13 - Tekst to GNU Texinfo (.texi) transpiler.

Closes the inspiration cycle with GNU Texinfo by emitting valid .texi
output from a Tekst AST. Uses only the Python standard library.
"""

from html import escape

from .ast_nodes import (
    Document, Heading, Paragraph, Block, List, ListItem,
    DefinitionList, DefinitionItem, Table, TableRow, TableCell,
    Image, CodeBlock,
)
from .inline_parser import parse_inline


def _texi_escape(text: str) -> str:
    """Escape characters special to Texinfo."""
    text = text.replace('@', '@@')
    text = text.replace('{', '@{')
    text = text.replace('}', '@}')
    return text


def _render_inline_texi(parts) -> str:
    """Render inline parts into Texinfo markup."""
    out = []
    for kind, value, extra in parts:
        value = _texi_escape(value)
        if kind == 'text':
            out.append(value)
        elif kind == 'bold':
            out.append('@strong{%s}' % value)
        elif kind == 'italic':
            out.append('@emph{%s}' % value)
        elif kind == 'code':
            out.append('@code{%s}' % value)
        elif kind == 'kbd':
            out.append('@kbd{%s}' % value)
        elif kind == 'var':
            out.append('@var{%s}' % value)
        elif kind == 'link':
            out.append('@uref{%s,%s}' % (_texi_escape(extra or ''), value))
        elif kind == 'ref':
            out.append('@ref{%s,,#%s}' % (value, _texi_escape(extra or '')))
    return ''.join(out)


def render_document(doc: Document) -> str:
    """Render a Tekst AST into a GNU Texinfo (.texi) document string."""
    lines = []
    title = doc.metadata.get('title', 'Untitled')
    author = doc.metadata.get('author', '')
    version = doc.metadata.get('version', '')

    lines.append('\\input texinfo')
    lines.append('@c %s - Tekst document' % _texi_escape(title))
    lines.append('@settitle %s' % _texi_escape(title))
    if author:
        lines.append('@author %s' % _texi_escape(author))
    if version:
        lines.append('@set %s version' % _texi_escape(version))
    lines.append('')
    lines.append('@copying')
    lines.append('This document was produced by Tekst.')
    lines.append('@end copying')
    lines.append('')
    lines.append('@title %s' % _texi_escape(title))
    if author:
        lines.append('@author %s' % _texi_escape(author))
    if version:
        lines.insert(-1, '@version %s' % _texi_escape(version))
    lines.append('@page')
    lines.append('@contents')
    lines.append('@page')
    lines.append('')

    for node in doc.children:
        lines.extend(_render_node(node))

    lines.append('@bye')
    return '\n'.join(lines) + '\n'


def _render_node(node):
    from .ast_nodes import (
        Heading, Paragraph, Block, List, ListItem,
        DefinitionList, DefinitionItem, Table, Image, CodeBlock,
    )
    out = []
    if isinstance(node, Heading):
        cmd = {1: '@chapter', 2: '@section', 3: '@subsection'}.get(
            node.level, '@subsection')
        out.append('%s %s' % (cmd, _texi_escape(node.text)))
        out.append('')
    elif isinstance(node, Paragraph):
        out.append(_render_inline_texi(node.parts))
        out.append('')
    elif isinstance(node, Block):
        kind = node.kind
        inner = _render_inline_texi(node.parts)
        if kind == 'quote':
            out.append('@quotation')
            out.append(inner)
            out.append('@end quotation')
        else:
            # note / warn -> quotation with a label
            label = 'Note:' if kind == 'note' else 'Warning:'
            out.append('@quotation')
            out.append('@strong{%s} %s' % (_texi_escape(label), inner))
            out.append('@end quotation')
        out.append('')
    elif isinstance(node, List):
        if node.ordered:
            out.append('@enumerate')
        else:
            out.append('@itemize @bullet')
        for it in node.items:
            out.append('@item %s' % _render_inline_texi(it.parts))
        out.append('@end ' + ('enumerate' if node.ordered else 'itemize'))
        out.append('')
    elif isinstance(node, DefinitionList):
        out.append('@table @asis')
        for item in node.items:
            out.append('@item %s' % _render_inline_texi(item.term_parts))
            desc = _render_inline_texi(item.desc_parts)
            if desc:
                out.append('  %s' % desc)
        out.append('@end table')
        out.append('')
    elif isinstance(node, Table):
        out.append('@multitable @columnfractions @end')
        # Header
        if node.header:
            cells = [('@item %s' % _render_inline_texi(c.parts or [c.text]))
                     for c in node.header.cells]
            out.append(' '.join(cells))
        for row in node.rows:
            cells = [('@item %s' % _render_inline_texi(c.parts or c.text))
                     for c in row.cells]
            out.append(' '.join(cells))
        out.append('@end multitable')
        out.append('')
    elif isinstance(node, Image):
        out.append('@image{%s,,,%s}' % (_texi_escape(node.src),
                                         _texi_escape(node.caption or node.src)))
        out.append('')
    elif isinstance(node, CodeBlock):
        out.append('@example')
        out.append(_texi_escape(node.code))
        out.append('@end example')
        out.append('')
    return out


class TexinfoRenderer:
    def __init__(self):
        pass

    def render(self, doc: Document) -> str:
        return render_document(doc)
