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

"""Module 19 - Native structured XML (.xml) renderer.

Serialises the Tekst AST into clean, pretty-printed, well-formed XML 1.0
using only the Python standard library.  All text is manually XML-escaped
(&amp;, &lt;, &gt;, &quot;, &apos;) -- no external libraries are used.

Schema (semantic, self-describing):

    <?xml version="1.0" encoding="UTF-8"?>
    <tekst version="1.0">
      <metadata>
        <meta key="title">...</meta>
      </metadata>
      <body>
        <heading level="1" id="...">...</heading>
        <paragraph>Texto com <bold>negrito</bold>, <italic>it\u00e1lico</italic>,
          <kbd>Ctrl+C</kbd>, <var>arg</var> e <link href="...">...</link></paragraph>
        <callout type="note">...</callout>
        <list ordered="false"><item>...</item></list>
        <definitions><entry><term>...</term><definition>...</definition></entry></definitions>
        <table><head><row><cell align="left">...</cell></row></head><rows>...</rows></table>
        <image src="..." caption="..." width="..." align="..." />
        <codeblock language="python">...</codeblock>
      </body>
    </tekst>
"""

from xml.sax.saxutils import escape as _xml_escape
from typing import List


def _escape_attr(text: str) -> str:
    """Escape a string for use inside an XML attribute value."""
    return _xml_escape(text, {"\"": "&quot;", "'": "&apos;"})


def _escape_text(text: str) -> str:
    """Escape a string for use inside XML element text content."""
    return _xml_escape(text)


def _inline_to_xml(parts) -> str:
    """Convert inline parser parts into XML inline markup."""
    out: List[str] = []
    for kind, value, extra in parts:
        if kind == "text":
            out.append(_escape_text(value))
        elif kind == "bold":
            out.append("<bold>%s</bold>" % _escape_text(value))
        elif kind == "italic":
            out.append("<italic>%s</italic>" % _escape_text(value))
        elif kind == "code":
            out.append("<code>%s</code>" % _escape_text(value))
        elif kind == "kbd":
            out.append("<kbd>%s</kbd>" % _escape_text(value))
        elif kind == "var":
            out.append("<var>%s</var>" % _escape_text(value))
        elif kind == "link":
            href = _escape_attr(extra or "")
            out.append('<link href="%s">%s</link>' % (href, _escape_text(value)))
        elif kind == "ref":
            out.append('<ref anchor="%s">%s</ref>' % (_escape_attr(extra or ""), _escape_text(value)))
        else:
            out.append(_escape_text(str(value)))
    return "".join(out)


class XmlRenderer:
    """Converts a Tekst Document into structured Tekst XML."""

    def render(self, doc, output_path: str) -> int:
        """Render the document to an XML file. Returns byte count."""
        lines: List[str] = []
        lines.append('<?xml version="1.0" encoding="UTF-8"?>')
        lines.append('<tekst version="1.0">')

        # Metadata
        lines.append('  <metadata>')
        for key, value in sorted(doc.metadata.items()):
            lines.append('    <meta key="%s">%s</meta>' % (
                _escape_attr(key), _escape_text(str(value))))
        lines.append('  </metadata>')

        # Body
        lines.append('  <body>')
        self._render_children(doc.children, lines, indent=4)
        lines.append('  </body>')

        lines.append('</tekst>')

        payload = ("\n".join(lines) + "\n").encode("utf-8")
        with open(output_path, "wb") as f:
            f.write(payload)
        return len(payload)

    # ------------------------------------------------------------------ #
    # Children
    # ------------------------------------------------------------------ #
    def _render_children(self, children, lines: List[str], indent: int) -> None:
        pad = " " * indent
        from .ast_nodes import (
            Heading, Paragraph, Block, List, ListItem,
            DefinitionList, DefinitionItem, Table, TableRow, TableCell,
            Image, CodeBlock,
        )
        anchor_counter = [0]

        for child in children:
            if isinstance(child, Heading):
                anchor_counter[0] += 1
                anchor = child.anchor or "h%d" % anchor_counter[0]
                lines.append('%s<heading level="%d" id="%s">%s</heading>' % (
                    pad, child.level, _escape_attr(anchor),
                    _inline_to_xml(child.parts) if hasattr(child, 'parts')
                    else _escape_text(child.text)))
            elif isinstance(child, Paragraph):
                lines.append('%s<paragraph>%s</paragraph>' % (
                    pad, _inline_to_xml(child.parts)))
            elif isinstance(child, Block):
                lines.append('%s<callout type="%s">%s</callout>' % (
                    pad, _escape_attr(child.kind), _inline_to_xml(child.parts)))
            elif isinstance(child, List):
                ordered = "true" if child.ordered else "false"
                lines.append('%s<list ordered="%s">' % (pad, ordered))
                for item in child.items:
                    lines.append('%s  <item>%s</item>' % (
                        pad, _inline_to_xml(item.parts)))
                lines.append('%s</list>' % pad)
            elif isinstance(child, DefinitionList):
                lines.append('%s<definitions>' % pad)
                for item in child.items:
                    lines.append('%s  <entry>' % pad)
                    lines.append('%s    <term>%s</term>' % (
                        pad, _inline_to_xml(item.term_parts)))
                    lines.append('%s    <definition>%s</definition>' % (
                        pad, _inline_to_xml(item.desc_parts)))
                    lines.append('%s  </entry>' % pad)
                lines.append('%s</definitions>' % pad)
            elif isinstance(child, Table):
                lines.append('%s<table>' % pad)
                if child.header:
                    lines.append('%s  <head>' % pad)
                    lines.append('%s    <row>' % pad)
                    for cell in child.header.cells:
                        lines.append('%s      <cell align="%s">%s</cell>' % (
                            pad, _escape_attr(cell.align),
                            _inline_to_xml(cell.parts) if cell.parts else _escape_text(cell.text)))
                    lines.append('%s    </row>' % pad)
                    lines.append('%s  </head>' % pad)
                lines.append('%s  <rows>' % pad)
                for row in child.rows:
                    lines.append('%s    <row>' % pad)
                    for cell in row.cells:
                        lines.append('%s      <cell align="%s">%s</cell>' % (
                            pad, _escape_attr(cell.align),
                            _inline_to_xml(cell.parts) if cell.parts else _escape_text(cell.text)))
                    lines.append('%s    </row>' % pad)
                lines.append('%s  </rows>' % pad)
                lines.append('%s</table>' % pad)
            elif isinstance(child, Image):
                lines.append('%s<image src="%s" caption="%s" width="%s" align="%s" />' % (
                    pad, _escape_attr(child.src or ""),
                    _escape_attr(child.caption or ""),
                    _escape_attr(child.width or ""),
                    _escape_attr(child.align or "")))
            elif isinstance(child, CodeBlock):
                lang = _escape_attr(child.language or "")
                lines.append('%s<codeblock language="%s">%s</codeblock>' % (
                    pad, lang, _escape_text(child.code or "")))
