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

"""Module 2 - Lexical Analyzer (Scanner) made from scratch, character by character.

Reads the source text character by character, identifies each line by its prefix
and produces a stream of Tokens (see tokens.py). Uses only the Python standard library.
"""

from .tokens import Token, TokenType


class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    # ------------------------------------------------------------------ #
    # Low-level helpers (character-by-character reading)
    # ------------------------------------------------------------------ #
    def _peek(self) -> str:
        if self.pos < len(self.text):
            return self.text[self.pos]
        return ""

    def _advance(self) -> str:
        ch = self._peek()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    # ------------------------------------------------------------------ #
    # Main entry point
    # ------------------------------------------------------------------ #
    def tokenize(self):
        """Returns the list of Tokens of the file."""
        tokens = []

        while self.pos < len(self.text):
            # Blank line
            if self._peek() in ("\n", "\r", ""):
                self._consume_line_break()
                tokens.append(
                    Token(TokenType.BLANK, "", self.line, self.column, 0, "")
                )
                continue

            # Capture the full line (including leading indentation spaces)
            raw = self._read_line_content()
            self._consume_line_break()  # consume the \n (or \r\n) that ended the line

            # Calculate indentation by counting leading spaces of raw
            indent = 0
            for ch in raw:
                if ch == " ":
                    indent += 1
                else:
                    break

            stripped = raw.strip()

            token = self._classify_line(stripped, indent, raw)
            tokens.append(token)

        tokens.append(Token(TokenType.EOF, "", self.line, self.column, 0, ""))
        return tokens

    def _consume_line_break(self):
        """Consume a line break (\n, \r\n or \r)."""
        if self._peek() == "\r":
            self._advance()
        if self._peek() == "\n":
            self._advance()

    def _read_line_content(self) -> str:
        """Reads characters until end of line (without including the break)."""
        buf = []
        while self.pos < len(self.text):
            ch = self._peek()
            if ch in ("\n", "\r"):
                break
            buf.append(self._advance())
        return "".join(buf)

    # ------------------------------------------------------------------ #
    # Classification of a line by its prefix
    # ------------------------------------------------------------------ #
    def _classify_line(self, stripped: str, indent: int, raw: str) -> Token:
        if not stripped:
            return Token(TokenType.BLANK, "", 1, 1, indent, raw)

        # Document metadata: : key: value
        if stripped.startswith(":"):
            return Token(TokenType.METADATA, stripped, 1, 1, indent, raw)

        # Headings: =, ==, === ...
        if stripped.startswith("="):
            level = 0
            i = 0
            while i < len(stripped) and stripped[i] == "=":
                level += 1
                i += 1
            text = stripped[i:].strip()
            return Token(TokenType.HEADING, text, 1, 1, indent, raw, level=level)

        # Semantic blocks: ! note / ! warn / ! quote
        if stripped.startswith("!"):
            rest = stripped[1:].strip()
            kind = rest.split()[0] if rest else ""
            if kind == "note":
                return Token(TokenType.BLOCK_NOTE, rest, 1, 1, indent, raw)
            if kind == "warn":
                return Token(TokenType.BLOCK_WARN, rest, 1, 1, indent, raw)
            if kind == "quote":
                return Token(TokenType.BLOCK_QUOTE, rest, 1, 1, indent, raw)
            return Token(TokenType.PARAGRAPH, stripped, 1, 1, indent, raw)

        # Unordered list: - item
        if stripped.startswith("- "):
            return Token(TokenType.LIST_UNORDERED, stripped[2:], 1, 1, indent, raw)

        # Ordered list: # item
        if stripped.startswith("# "):
            return Token(TokenType.LIST_ORDERED, stripped[2:], 1, 1, indent, raw)

        # Definition list: ? term
        if stripped.startswith("? "):
            return Token(TokenType.DEFINITION_TERM, stripped[2:], 1, 1, indent, raw)

        # Table: | row
        if stripped.startswith("|"):
            return Token(TokenType.TABLE_ROW, stripped, 1, 1, indent, raw)

        # Image: @ path "caption" {attrs}
        if stripped.startswith("@"):
            return Token(TokenType.IMAGE, stripped[1:].strip(), 1, 1, indent, raw)

        # Code blocks: ```
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            return Token(TokenType.CODE_FENCE_OPEN, lang, 1, 1, indent, raw)

        # Plain paragraph
        return Token(TokenType.PARAGRAPH, stripped, 1, 1, indent, raw)
