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

"""Module 3 - Abstract Syntax Tree nodes (Document, Heading, Block, Table, Image, etc.).

All nodes are lightweight dataclasses. Implemented from scratch.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Node:
    """Base AST node."""
    pass


@dataclass
class Document(Node):
    """Root node of the document."""
    metadata: dict = field(default_factory=dict)
    children: List[Node] = field(default_factory=list)


@dataclass
class Heading(Node):
    level: int
    text: str
    anchor: str = ""


@dataclass
class Paragraph(Node):
    """Paragraph with inline content (list of parts from inline_parser)."""
    parts: List = field(default_factory=list)


@dataclass
class Block(Node):
    """Semantic block (! note / ! warn / ! quote)."""
    kind: str  # 'note', 'warn', 'quote'
    parts: List = field(default_factory=list)


@dataclass
class ListItem(Node):
    text: str
    parts: List = field(default_factory=list)
    ordered: bool = False


@dataclass
class List(Node):
    items: List[ListItem] = field(default_factory=list)
    ordered: bool = False


@dataclass
class DefinitionItem(Node):
    term: str
    term_parts: List = field(default_factory=list)
    description: str = ""
    desc_parts: List = field(default_factory=list)


@dataclass
class DefinitionList(Node):
    items: List[DefinitionItem] = field(default_factory=list)


@dataclass
class TableCell(Node):
    text: str
    parts: List = field(default_factory=list)
    align: str = "left"  # 'left', 'right', 'center'


@dataclass
class TableRow(Node):
    cells: List[TableCell] = field(default_factory=list)


@dataclass
class Table(Node):
    header: TableRow
    rows: List[TableRow] = field(default_factory=list)


@dataclass
class Image(Node):
    src: str
    caption: str = ""
    width: Optional[str] = None
    align: Optional[str] = None


@dataclass
class CodeBlock(Node):
    language: str = ""
    code: str = ""
