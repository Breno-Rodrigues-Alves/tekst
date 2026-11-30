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

"""Module 1 - Token definitions, TokenType (Enum) and line/column tracking.

Fully implemented from scratch, using only the Python standard library.
"""

from enum import Enum, auto


class TokenType(Enum):
    # Document metadata (: key: value)
    METADATA = auto()
    # Headings (=, ==, ===)
    HEADING = auto()
    # Semantic blocks (! note, ! warn, ! quote)
    BLOCK_NOTE = auto()
    BLOCK_WARN = auto()
    BLOCK_QUOTE = auto()
    # Lists (- unordered, # ordered) and definitions (? term)
    LIST_UNORDERED = auto()
    LIST_ORDERED = auto()
    DEFINITION_TERM = auto()
    # Tables (| row)
    TABLE_ROW = auto()
    # Images (@ path "caption" {attrs})
    IMAGE = auto()
    # Code blocks (``` )
    CODE_FENCE_OPEN = auto()
    CODE_FENCE_CLOSE = auto()
    # Paragraph / plain text
    PARAGRAPH = auto()
    # Blank line (separator)
    BLANK = auto()
    # End of file
    EOF = auto()


class Token:
    """Represents a single token with type, value, position and indentation."""

    def __init__(
        self,
        type: TokenType,
        value: str = "",
        line: int = 1,
        column: int = 1,
        indent: int = 0,
        raw: str = "",
        level: int = 0,
    ):
        self.type = type
        self.value = value
        self.line = line
        self.column = column
        self.indent = indent
        self.raw = raw
        self.level = level

    def __repr__(self):
        return (
            f"Token({self.type.name}, {self.value!r}, "
            f"line={self.line}, col={self.column}, indent={self.indent})"
        )

    def __eq__(self, other):
        if not isinstance(other, Token):
            return NotImplemented
        return (
            self.type == other.type
            and self.value == other.value
            and self.line == other.line
            and self.column == other.column
            and self.indent == other.indent
        )
