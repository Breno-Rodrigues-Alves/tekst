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

"""Module 6 - Semantic HTML5 generator with optional embedded modern CSS.

Renders the AST (module 3) into HTML5. Uses only the Python standard library.
"""

from html import escape

from .inline_parser import render_inline_html
from .html_themes import get_theme


def _render_inline(parts) -> str:
    return render_inline_html(parts)


def _render_block(kind: str, parts) -> str:
    """Renders a semantic block (! note / ! warn / ! quote)."""
    css_class = "block block-" + kind
    if kind == "quote":
        tag = "blockquote"
        inner = _render_inline(parts)
        return '<%s class="%s">%s</%s>' % (tag, css_class, inner, tag)
    inner = _render_inline(parts)
    return '<div class="%s">%s</div>' % (css_class, inner)


def _render_table(table) -> str:
    def cell_html(cell, tag):
        align = cell.align
        style = ''
        if align == 'right':
            style = ' style="text-align: right;"'
        elif align == 'center':
            style = ' style="text-align: center;"'
        cell_parts = cell.parts if cell.parts else [("text", cell.text, None)]
        return '<%s%s>%s</%s>' % (tag, style, _render_inline(cell_parts), tag)

    thead = ''
    if table.header:
        cells = ''.join(cell_html(c, 'th') for c in table.header.cells)
        thead = '<thead><tr>%s</tr></thead>' % cells

    tbody = ''
    for row in table.rows:
        cells = ''.join(cell_html(c, 'td') for c in row.cells)
        tbody += '<tr>%s</tr>' % cells

    return '<table>%s<tbody>%s</tbody></table>' % (thead, tbody)


def _render_image(img) -> str:
    attrs = ' src="%s" alt="%s"' % (escape(img.src), escape(img.caption or img.src))
    styles = []
    if img.width:
        styles.append('width: %s' % escape(img.width))
    if img.align == 'center':
        styles.append('display: block; margin-left: auto; margin-right: auto')
    if styles:
        attrs += ' style="%s"' % "; ".join(styles)
    figure_inner = '<img%s>' % attrs
    if img.caption:
        figure_inner += '<figcaption>%s</figcaption>' % escape(img.caption)
    return '<figure>%s</figure>' % figure_inner


def _render_code(code_block) -> str:
    lang = code_block.language or ''
    classes = ' class="language-%s"' % escape(lang) if lang else ''
    return '<pre><code%s>%s</code></pre>' % (classes, escape(code_block.code))


CSS = """
:root {
  --bg: #ffffff;
  --fg: #1a1a1a;
  --muted: #555555;
  --border: #cccccc;
  --code-bg: #f6f8fa;
  --accent: #2563eb;
  --note-bg: #e7f3ff;
  --note-border: #2563eb;
  --warn-bg: #fffbeb;
  --warn-border: #d97706;
  --quote-bg: #f1f5f9;
  --quote-border: #64748b;
}
* { box-sizing: border-box; }
body {
  font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
  max-width: 800px; margin: 40px auto; padding: 0 20px;
  color: var(--fg); background: var(--bg); line-height: 1.6;
}
h1, h2, h3 { margin-top: 1.6rem; }
h1 { font-size: 2rem; border-bottom: 2px solid var(--border); padding-bottom: 0.4rem; }
h2 { font-size: 1.5rem; }
h3 { font-size: 1.25rem; }
a { color: var(--accent); text-decoration: underline; }
p { margin: 1rem 0; }
b { font-weight: 700; }
i { font-style: italic; }
code { background: var(--code-bg); padding: 0.15em 0.35em; border-radius: 3px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.9em; }
pre { background: var(--code-bg); padding: 1rem; border-radius: 6px; overflow-x: auto; }
pre code { background: transparent; padding: 0; }
kbd {
  background: #eee; border: 1px solid #bbb; border-radius: 4px;
  padding: 0.1em 0.4em; font-family: ui-monospace, monospace; font-size: 0.85em;
}
var { color: #b00020; font-style: italic; }
ul, ol { margin: 1rem 0 1rem 1.5rem; }
li { margin: 0.35rem 0; }
dl { margin: 1rem 0; }
dt { font-weight: 700; margin: 0.8rem 0 0.2rem 0; }
dd { margin: 0 0 0.8rem 1.2rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { border: 1px solid var(--border); padding: 0.5rem 0.75rem; text-align: left; }
th { background: #f4f6f8; font-weight: 700; }
figure { margin: 1rem 0; text-align: center; }
figure img { max-width: 100%; height: auto; border-radius: 6px; }
figcaption { margin-top: 0.4rem; font-size: 0.9em; color: var(--muted); }
.block { padding: 0.8rem 1rem; border-left: 4px solid; border-radius: 0 6px 6px 0; margin: 1rem 0; }
.block-note { background: var(--note-bg); border-left-color: var(--note-border); }
.block-warn { background: var(--warn-bg); border-left-color: var(--warn-border); }
.block-quote { background: var(--quote-bg); border-left-color: var(--quote-border); }
blockquote { margin: 0; padding: 0; }

/* Dark theme */
body.dark {
  --bg: #0f172a; --fg: #e2e8f0; --muted: #94a3b8;
  --border: #334155; --code-bg: #1e293b; --accent: #60a5fa;
  --note-bg: #1e3a5c; --note-border: #60a5fa;
  --warn-bg: #451a03; --warn-border: #fbbf24;
  --quote-bg: #1e293b; --quote-border: #64748b;
}
body.dark table th { background: #334155; }
body.dark .block-note { background: var(--note-bg); }
body.dark .block-warn { background: var(--warn-bg); }
body.dark .block-quote { background: var(--quote-bg); }
body.dark code, body.dark pre { background: #0f172a; }
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{css}</style>
</head>
<body class="{theme}">
{body}
</body>
</html>
"""


def render_document(doc, title: str = "Tekst", standalone: bool = True, theme: str = "light") -> str:
    """Renders the AST into HTML5."""
    body_parts = []

    for node in doc.children:
        body_parts.append(_render_node(node))

    body = "\n".join(body_parts)

    if standalone:
        # Map the legacy "light" theme to the "default" theme in html_themes.
        theme_name = "default" if theme == "light" else theme
        return HTML_TEMPLATE.format(
            title=escape(title),
            css=get_theme(theme_name),
            theme=theme_name,
            body=body,
        )
    return body


def _render_node(node) -> str:
    from .ast_nodes import (
        Heading, Paragraph, Block, List, ListItem,
        DefinitionList, DefinitionItem, Table, Image, CodeBlock,
    )

    if isinstance(node, Heading):
        return '<h%d id="%s">%s</h%d>' % (
            node.level, escape(node.anchor), _render_inline([("text", node.text, None)]), node.level
        )

    if isinstance(node, Paragraph):
        return '<p>%s</p>' % _render_inline(node.parts)

    if isinstance(node, Block):
        return _render_block(node.kind, node.parts)

    if isinstance(node, List):
        tag = 'ol' if node.ordered else 'ul'
        items = ''.join('<li>%s</li>' % _render_inline(it.parts) for it in node.items)
        return '<%s>%s</%s>' % (tag, items, tag)

    if isinstance(node, DefinitionList):
        dt_dd = ''
        for item in node.items:
            dt_dd += '<dt>%s</dt>' % _render_inline(item.term_parts)
            dt_dd += '<dd>%s</dd>' % _render_inline(item.desc_parts)
        return '<dl>%s</dl>' % dt_dd

    if isinstance(node, Table):
        return _render_table(node)

    if isinstance(node, Image):
        return _render_image(node)

    if isinstance(node, CodeBlock):
        return _render_code(node)

    return ''
