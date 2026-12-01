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

"""Module 20 - Native DocBook 5.0 (.xml) renderer.

Serialises the Tekst AST into DocBook 5.0 XML, using only the Python
standard library.  All text is manually XML-escaped; no external
libraries are used.

Root element:

    <?xml version="1.0" encoding="UTF-8"?>
    <article xmlns="http://docbook.org"
             xmlns:xlink="http://www.w3.org/1999/xlink"
             version="5.0" xml:lang="en">
      <info>
        <title>...</title>
        <author><personname>...</personname></author>
        <releaseinfo>...</releaseinfo>
      </info>
      <section xml:id="...">
        <title>...</title>
        <para>Texto com <emphasis role="bold">negrito</emphasis>,
          <emphasis>it\u00e1lico</emphasis>, <code>c\u00f3digo</code>,
          <keycap>Ctrl+C</keycap>, <replaceable>arg</replaceable>,
          <link xlink:href="...">...</link>,
          <xref linkend="..."/></para>
        <note>...</note>
        <warning>...</warning>
        <blockquote>...</blockquote>
        <itemizedlist><listitem><para>...</para></listitem></itemizedlist>
        <orderedlist><listitem><para>...</para></listitem></orderedlist>
        <variablelist>
          <varlistentry><term>...</term><listitem><para>...</para></listitem></varlistentry>
        </variablelist>
        <informaltable>
          <tgroup cols="N">
            <thead><row><entry>...</entry></row></thead>
            <tbody><row><entry align="...">...</entry></row></tbody>
          </tgroup>
        </informaltable>
        <figure><title>...</title>
          <mediaobject><imageobject><imagedata fileref="..." width="..."/></imageobject></mediaobject>
        </figure>
        <programlisting language="...">...</programlisting>
      </section>
    </article>
"""

from xml.sax.saxutils import escape as _xml_escape
from typing import List


def _escape_attr(text: str) -> str:
    """Escape a string for use inside an XML attribute value."""
    return _xml_escape(text, {"\"": "&quot;", "'": "&apos;"})


def _escape_text(text: str) -> str:
    """Escape a string for use inside XML element text content."""
    return _xml_escape(text)


def _inline_to_docbook(parts) -> str:
    """Convert inline parser parts into DocBook inline markup."""
    out: List[str] = []
    for kind, value, extra in parts:
        if kind == "text":
            out.append(_escape_text(value))
        elif kind == "bold":
            out.append('<emphasis role="bold">%s</emphasis>' % _escape_text(value))
        elif kind == "italic":
            out.append('<emphasis>%s</emphasis>' % _escape_text(value))
        elif kind == "code":
            out.append('<code>%s</code>' % _escape_text(value))
        elif kind == "kbd":
            out.append('<keycap>%s</keycap>' % _escape_text(value))
        elif kind == "var":
            out.append('<replaceable>%s</replaceable>' % _escape_text(value))
        elif kind == "link":
            href = _escape_attr(extra or "")
            out.append('<link xlink:href="%s">%s</link>' % (href, _escape_text(value)))
        elif kind == "ref":
            out.append('<xref linkend="%s"/>' % _escape_attr(extra or ""))
        else:
            out.append(_escape_text(str(value)))
    return "".join(out)


class DocBookRenderer:
    """Converts a Tekst Document into DocBook 5.0 XML."""

    def render(self, doc, output_path: str) -> int:
        """Render the document to a DocBook 5.0 XML file. Returns byte count."""
        lines: List[str] = []
        lines.append('<?xml version="1.0" encoding="UTF-8"?>')
        lines.append(
            '<article xmlns="http://docbook.org"'
            ' xmlns:xlink="http://www.w3.org/1999/xlink"'
            ' version="5.0" xml:lang="en">')

        # Info block from metadata
        lines.append('  <info>')
        title = doc.metadata.get("title", "")
        author = doc.metadata.get("author", "")
        version = doc.metadata.get("version", "")
        status = doc.metadata.get("status", "")
        if title:
            lines.append('    <title>%s</title>' % _escape_text(title))
        if author:
            lines.append('    <author><personname>%s</personname></author>' % _escape_text(author))
        if version:
            lines.append('    <releaseinfo>version %s</releaseinfo>' % _escape_text(version))
        if status:
            lines.append('    <releaseinfo>status: %s</releaseinfo>' % _escape_text(status))
        lines.append('  </info>')

        # Body sections
        anchor_counter = [0]
        self._render_children(doc.children, lines, indent=2, anchor_counter=anchor_counter)

        lines.append('</article>')

        payload = ("\n".join(lines) + "\n").encode("utf-8")
        with open(output_path, "wb") as f:
            f.write(payload)
        return len(payload)

    # ------------------------------------------------------------------ #
    # Children / sections
    # ------------------------------------------------------------------ #
    def _render_children(self, children, lines: List[str], indent: int,
                         anchor_counter: List[int], parent_section_level: int = 0) -> None:
        pad = " " * indent
        from .ast_nodes import (
            Heading, Paragraph, Block, List, ListItem,
            DefinitionList, DefinitionItem, Table, TableRow, TableCell,
            Image, CodeBlock,
        )

        for child in children:
            if isinstance(child, Heading):
                anchor_counter[0] += 1
                anchor = child.anchor or "sec%d" % anchor_counter[0]
                # Only nest sections for H1/H2/H3; deeper levels are headings
                if child.level <= 3:
                    lines.append('%s<section xml:id="%s">' % (pad, _escape_attr(anchor)))
                    lines.append('%s  <title>%s</title>' % (pad, _escape_text(child.text)))
                    # Render following siblings that belong to this section
                    # (handled by recursion through the same list is not
                    #  possible here; we render inline content directly)
                    lines.append('%s</section>' % pad)
                else:
                    # Treat deeper headings as formal titles inside content
                    lines.append('%s<title>%s</title>' % (pad, _escape_text(child.text)))
            elif isinstance(child, Paragraph):
                lines.append('%s<para>%s</para>' % (pad, _inline_to_docbook(child.parts)))
            elif isinstance(child, Block):
                dtype = child.kind  # note, warn, quote
                db_tag = {"note": "note", "warn": "warning", "quote": "blockquote"}.get(
                    dtype, "note")
                lines.append('<%s>%s</%s>' % (db_tag, _inline_to_docbook(child.parts), db_tag))
                # Fix indent for block-level
                lines[-1] = '%s<%s>%s</%s>' % (pad, db_tag, _inline_to_docbook(child.parts), db_tag)
            elif isinstance(child, List):
                list_tag = "orderedlist" if child.ordered else "itemizedlist"
                lines.append('%s<%s>' % (pad, list_tag))
                for item in child.items:
                    lines.append('%s  <listitem><para>%s</para></listitem>' % (
                        pad, _inline_to_docbook(item.parts)))
                lines.append('%s</%s>' % (pad, list_tag))
            elif isinstance(child, DefinitionList):
                lines.append('%s<variablelist>' % pad)
                for item in child.items:
                    lines.append('%s  <varlistentry>' % pad)
                    lines.append('%s    <term>%s</term>' % (
                        pad, _inline_to_docbook(item.term_parts)))
                    lines.append('%s    <listitem><para>%s</para></listitem>' % (
                        pad, _inline_to_docbook(item.desc_parts)))
                    lines.append('%s  </varlistentry>' % pad)
                lines.append('%s</variablelist>' % pad)
            elif isinstance(child, Table):
                all_rows = []
                col_count = 0
                if child.header:
                    all_rows.append(child.header.cells)
                    col_count = len(child.header.cells)
                for row in child.rows:
                    all_rows.append(row.cells)
                    col_count = max(col_count, len(row.cells))
                lines.append('%s<informaltable>' % pad)
                lines.append('%s  <tgroup cols="%d">' % (pad, col_count))
                if child.header:
                    lines.append('%s    <thead>' % pad)
                    lines.append('%s      <row>' % pad)
                    for cell in child.header.cells:
                        lines.append('%s        <entry>%s</entry>' % (
                            pad, _inline_to_docbook(cell.parts) if cell.parts else _escape_text(cell.text)))
                    lines.append('%s      </row>' % pad)
                    lines.append('%s    </thead>' % pad)
                lines.append('%s    <tbody>' % pad)
                for row in child.rows:
                    lines.append('%s      <row>' % pad)
                    for cell in row.cells:
                        align = cell.align
                        if align:
                            lines.append('%s        <entry align="%s">%s</entry>' % (
                                pad, _escape_attr(align),
                                _inline_to_docbook(cell.parts) if cell.parts else _escape_text(cell.text)))
                        else:
                            lines.append('%s        <entry>%s</entry>' % (
                                pad, _inline_to_docbook(cell.parts) if cell.parts else _escape_text(cell.text)))
                    lines.append('%s      </row>' % pad)
                lines.append('%s    </tbody>' % pad)
                lines.append('%s  </tgroup>' % pad)
                lines.append('%s</informaltable>' % pad)
            elif isinstance(child, Image):
                lines.append('%s<figure>' % pad)
                if child.caption:
                    lines.append('%s  <title>%s</title>' % (pad, _escape_text(child.caption)))
                lines.append('%s  <mediaobject>' % pad)
                lines.append('%s    <imageobject>' % pad)
                attrs = 'fileref="%s"' % _escape_attr(child.src or "")
                if child.width:
                    attrs += ' width="%s"' % _escape_attr(child.width)
                lines.append('%s      <imagedata %s/>' % (pad, attrs))
                lines.append('%s    </imageobject>' % pad)
                lines.append('%s  </mediaobject>' % pad)
                lines.append('%s</figure>' % pad)
            elif isinstance(child, CodeBlock):
                lang = _escape_attr(child.language or "")
                lines.append('%s<programlisting language="%s">%s</programlisting>' % (
                    pad, lang, _escape_text(child.code or "")))
