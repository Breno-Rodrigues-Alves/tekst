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

"""Module 11 - Automatic Table of Contents generator and cross-reference anchors.

Extracts the heading hierarchy (=, ==, ===) from the Tekst AST to build
navigable tables of contents for HTML, Markdown and PDF output.
"""

import re
from html import escape

from .ast_nodes import Document, Heading


def slugify(text: str) -> str:
    """Generate a stable anchor ID from heading text."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s-]+", "-", text).strip("-")
    return text or "section"


def extract_headings(doc: Document):
    """Return a list of (level, text, anchor) tuples from the document AST."""
    headings = []
    for node in doc.children:
        if isinstance(node, Heading):
            headings.append((node.level, node.text, node.anchor or slugify(node.text)))
    return headings


def render_toc_html(headings, title: str = "Table of Contents") -> str:
    """Render headings as a nested HTML table of contents with links."""
    lines = []
    lines.append('<nav class="toc">')
    lines.append('<h2>%s</h2>' % escape(title))
    # Build nested lists by level
    stack = []  # list of (level, list_index)
    root_items = []
    current_parent = root_items

    for level, text, anchor in headings:
        item = {'level': level, 'text': text, 'anchor': anchor, 'children': []}
        # Pop stack until we find a parent with smaller level
        while stack and stack[-1][0] >= level:
            stack.pop()
        if stack:
            stack[-1][1]['children'].append(item)
        else:
            root_items.append(item)
        stack.append((level, item))

    def emit(items):
        if not items:
            return ''
        out = ['<ul>']
        for it in items:
            out.append('<li><a href="#%s">%s</a>' % (it['anchor'], escape(it['text'])))
            if it['children']:
                out.append(emit(it['children']))
            out.append('</li>')
        out.append('</ul>')
        return '\n'.join(out)

    lines.append(emit(root_items))
    lines.append('</nav>')
    return '\n'.join(lines)


def render_toc_md(headings, title: str = "Table of Contents") -> str:
    """Render headings as a Markdown table of contents with links."""
    lines = []
    lines.append('## %s' % title)
    lines.append('')
    for level, text, anchor in headings:
        indent = '  ' * (level - 1)
        marker = '- ' if level == 1 else '  - '
        lines.append('%s%s [%s](#%s)' % (indent, marker, text, anchor))
    return '\n'.join(lines)


def render_toc_pdf_text(headings) -> str:
    """Render headings as plain text suitable for PDF inclusion."""
    lines = []
    lines.append('Table of Contents')
    lines.append('=' * 18)
    for level, text, anchor in headings:
        indent = '    ' * (level - 1)
        lines.append('%s%s' % (indent, text))
    return '\n'.join(lines)


class TOCGenerator:
    """Convenience wrapper around the TOC functions."""

    def __init__(self, doc: Document):
        self.doc = doc
        self.headings = extract_headings(doc)

    def html(self, title: str = "Table of Contents") -> str:
        return render_toc_html(self.headings, title)

    def markdown(self, title: str = "Table of Contents") -> str:
        return render_toc_md(self.headings, title)

    def pdf_text(self) -> str:
        return render_toc_pdf_text(self.headings)

    def anchors(self) -> dict:
        """Return {anchor: heading_text} for cross-reference resolution."""
        return {anchor: text for _level, text, anchor in self.headings}
