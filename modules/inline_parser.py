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

"""Module 4 - Sub-parser dedicated to inline formatting, links, keys and variables.

Receives raw text and returns a list of "inline parts".
Each part is a tuple: (kind, value, extra)
  kind in: 'text', 'bold', 'italic', 'code', 'kbd', 'var', 'link', 'ref'
  extra:   URL for 'link', anchor (without '#') for 'ref', None for others.

Supports:
  * Bold:    *text*
  * Italic:  /text/
  * Code:    `code`
  * Key:     [Ctrl+C]
  * Variable: <file>
  * External link: [text](url)
  * Internal link: [text](#anchor)
  * Escape: \\* \\/ \\[ \\< \\\\
"""

# Characters that, when preceded by a backslash, are rendered literally.
_ESCAPABLE = set(r"* / [ < \\".split())


def parse_inline(text: str):
    """Converts raw text into a list of inline parts."""
    parts = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]

        # --- Escape: \ followed by any character -> literal ---
        if ch == "\\" and i + 1 < n:
            parts.append(("text", text[i + 1], None))
            i += 2
            continue

        # --- Inline code: `...` ---
        if ch == "`":
            j = i + 1
            while j < n and text[j] != "`":
                j += 1
            if j < n:
                parts.append(("code", text[i + 1:j], None))
                i = j + 1
            else:
                parts.append(("text", ch, None))
                i += 1
            continue

        # --- Bold: *...* ---
        if ch == "*":
            j = i + 1
            while j < n and text[j] != "*":
                j += 1
            if j < n:
                parts.append(("bold", text[i + 1:j], None))
                i = j + 1
            else:
                parts.append(("text", ch, None))
                i += 1
            continue

        # --- Italic: /.../ ---
        if ch == "/":
            j = i + 1
            while j < n and text[j] != "/":
                j += 1
            if j < n:
                parts.append(("italic", text[i + 1:j], None))
                i = j + 1
            else:
                parts.append(("text", ch, None))
                i += 1
            continue

        # --- Key [ ... ] or Link [ ... ](url) / [](#anchor) ---
        if ch == "[":
            j = i + 1
            while j < n and text[j] != "]":
                j += 1
            if j < n:
                label = text[i + 1:j]
                k = j + 1
                if k < n and text[k] == "(":
                    m = k + 1
                    while m < n and text[m] != ")":
                        m += 1
                    if m < n:
                        url = text[k + 1:m]
                        if url.startswith("#"):
                            parts.append(("ref", label, url[1:]))
                        else:
                            parts.append(("link", label, url))
                        i = m + 1
                        continue
                # No '(' -> treat as key [Ctrl+C]
                parts.append(("kbd", label, None))
                i = j + 1
            else:
                parts.append(("text", ch, None))
                i += 1
            continue

        # --- Variable: <file> ---
        if ch == "<":
            j = i + 1
            while j < n and text[j] != ">":
                j += 1
            if j < n:
                parts.append(("var", text[i + 1:j], None))
                i = j + 1
            else:
                parts.append(("text", ch, None))
                i += 1
            continue

        # --- Plain text ---
        parts.append(("text", ch, None))
        i += 1

    return parts


def render_inline_html(parts) -> str:
    """Renders inline parts into HTML (escaping plain text)."""
    from html import escape

    out = []
    for kind, value, extra in parts:
        if kind == "text":
            out.append(escape(value))
        elif kind == "bold":
            out.append("<b>" + escape(value) + "</b>")
        elif kind == "italic":
            out.append("<i>" + escape(value) + "</i>")
        elif kind == "code":
            out.append("<code>" + escape(value) + "</code>")
        elif kind == "kbd":
            out.append("<kbd>" + escape(value) + "</kbd>")
        elif kind == "var":
            out.append("<var>" + escape(value) + "</var>")
        elif kind == "link":
            out.append('<a href="%s">%s</a>' % (escape(extra or "", quote=True), escape(value)))
        elif kind == "ref":
            out.append('<a href="#%s">%s</a>' % (escape(extra or "", quote=True), escape(value)))
    return "".join(out)


def render_inline_md(parts) -> str:
    """Renders inline parts into standard Markdown."""
    out = []
    for kind, value, extra in parts:
        if kind == "text":
            out.append(value)
        elif kind == "bold":
            out.append("**" + value + "**")
        elif kind == "italic":
            out.append("*" + value + "*")
        elif kind == "code":
            out.append("`" + value + "`")
        elif kind == "kbd":
            out.append("[%s]" % value)
        elif kind == "var":
            out.append("<%s>" % value)
        elif kind == "link":
            out.append("[%s](%s)" % (value, extra or ""))
        elif kind == "ref":
            out.append("[](#%s)" % (extra or ""))
    return "".join(out)
