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

"""Module 12 - Semantic linter/validator for Tekst documents.

Implements the ``tekst check`` command to detect:
  * broken internal links (``[text](#anchor)``),
  * missing image files (``@ path ...``),
  * missing required metadata fields.
"""

import os
import re
from .lexer import Lexer
from .parser import Parser
from .toc_generator import extract_headings


REQUIRED_METADATA = ('title',)


class ValidationIssue:
    def __init__(self, kind: str, message: str, line: int = None):
        self.kind = kind          # 'error', 'warning', 'info'
        self.message = message
        self.line = line

    def __str__(self):
        prefix = {
            'error': 'ERROR',
            'warning': 'WARNING',
            'info': 'INFO',
        }.get(self.kind, self.kind.upper())
        if self.line is not None:
            return '[%s] line %d: %s' % (prefix, self.line, self.message)
        return '[%s] %s' % (prefix, self.message)


def check_document(text: str, base_dir: str = None,
                   required_metadata=REQUIRED_METADATA):
    """Validate a Tekst document string.

    Returns a list of ValidationIssue objects.
    """
    issues = []
    base_dir = base_dir or os.getcwd()

    # Parse into AST
    lexer = Lexer(text)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    doc = parser.parse()

    # --- Metadata checks ---
    for field in required_metadata:
        if field not in doc.metadata or not doc.metadata[field].strip():
            issues.append(ValidationIssue(
                'error', "Missing required metadata field ': %s:'" % field))

    # --- Heading anchors (for internal link validation) ---
    headings = extract_headings(doc)
    anchors = {anchor for _level, _text, anchor in headings}

    # --- Walk the AST to find inline links and images ---
    def walk_parts(parts, line=None):
        for kind, value, extra in parts:
            if kind == 'ref':
                target = extra
                if target not in anchors:
                    issues.append(ValidationIssue(
                        'error',
                        "Broken internal reference '#%s' (no such heading)" % target,
                        line))
            elif kind == 'link':
                url = extra or ''
                if url.startswith('#'):
                    target = url[1:]
                    if target not in anchors:
                        issues.append(ValidationIssue(
                            'error',
                            "Broken internal link '#%s' (no such heading)" % target,
                            line))

    def walk_node(node, line=None):
        from .ast_nodes import (
            Heading, Paragraph, Block, List, ListItem,
            DefinitionList, DefinitionItem, Table, TableRow, TableCell,
            Image, CodeBlock,
        )
        if isinstance(node, Paragraph):
            walk_parts(node.parts, line)
        elif isinstance(node, Block):
            walk_parts(node.parts, line)
        elif isinstance(node, List):
            for item in node.items:
                walk_parts(item.parts, line)
        elif isinstance(node, DefinitionList):
            for item in node.items:
                walk_parts(item.term_parts, line)
                walk_parts(item.desc_parts, line)
        elif isinstance(node, Table):
            if node.header:
                for cell in node.header.cells:
                    walk_parts(cell.parts, line)
            for row in node.rows:
                for cell in row.cells:
                    walk_parts(cell.parts, line)
        elif isinstance(node, Image):
            src = node.src
            if src and not src.startswith(('http://', 'https://', 'data:')):
                candidate = os.path.join(base_dir, src)
                if not os.path.isfile(candidate):
                    issues.append(ValidationIssue(
                        'warning', "Image file not found: %s" % src, line))

    for node in doc.children:
        walk_node(node)

    return issues


def check_file(path: str, required_metadata=REQUIRED_METADATA) -> list:
    """Validate a .tkst file on disk. Returns a list of ValidationIssue."""
    base_dir = os.path.dirname(os.path.abspath(path))
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    return check_document(text, base_dir=base_dir,
                          required_metadata=required_metadata)


def report(issues: list) -> str:
    """Format validation issues into a human-readable report."""
    if not issues:
        return 'tekst check: no issues found.'
    lines = ['tekst check: %d issue(s) found:' % len(issues)]
    for issue in issues:
        lines.append('  %s' % issue)
    return '\n'.join(lines)
