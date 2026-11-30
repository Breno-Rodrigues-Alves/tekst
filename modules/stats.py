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

"""Module 16 - Document metrics analyzer.

Implements ``tekst stats arquivo.tkst``, displaying on the terminal:
total words, paragraphs, sections, tables, images and estimated reading time.
"""

from .lexer import Lexer
from .parser import Parser
from .toc_generator import extract_headings


# Average adult reading speed in words per minute.
WORDS_PER_MINUTE = 200


def count_inline_words(parts) -> int:
    """Count words across inline parts (roughly, whitespace-separated tokens)."""
    total = 0
    for kind, value, _extra in parts:
        if kind in ('link', 'ref'):
            total += len((value or '').split())
            total += len((_extra or '').split())
        else:
            total += len((value or '').split())
    return total


def analyze(doc) -> dict:
    """Analyze a Tekst AST and return a metrics dictionary."""
    words = 0
    paragraphs = 0
    sections = 0
    tables = 0
    images = 0
    code_blocks = 0
    lists = 0
    definition_lists = 0
    blocks = 0

    headings = extract_headings(doc)
    sections = len(headings)

    from .ast_nodes import (
        Heading, Paragraph, Block, List, ListItem,
        DefinitionList, DefinitionItem, Table, TableRow, TableCell,
        Image, CodeBlock,
    )

    def walk(node):
        nonlocal words, paragraphs, tables, images, code_blocks, lists
        nonlocal definition_lists, blocks
        if isinstance(node, Paragraph):
            paragraphs += 1
            words += count_inline_words(node.parts)
        elif isinstance(node, Block):
            blocks += 1
            words += count_inline_words(node.parts)
        elif isinstance(node, List):
            lists += 1
            for it in node.items:
                words += count_inline_words(it.parts)
        elif isinstance(node, DefinitionList):
            definition_lists += 1
            for it in node.items:
                words += count_inline_words(it.term_parts)
                words += count_inline_words(it.desc_parts)
        elif isinstance(node, Table):
            tables += 1
            if node.header:
                for cell in node.header.cells:
                    words += count_inline_words(cell.parts)
            for row in node.rows:
                for cell in row.cells:
                    words += count_inline_words(cell.parts)
        elif isinstance(node, Image):
            images += 1
            if node.caption:
                words += len(node.caption.split())
        elif isinstance(node, CodeBlock):
            code_blocks += 1
            words += len(node.code.split())

    for node in doc.children:
        walk(node)

    reading_time_minutes = max(1, round(words / WORDS_PER_MINUTE))
    reading_time_seconds = int(round(words / WORDS_PER_MINUTE * 60))

    return {
        'words': words,
        'paragraphs': paragraphs,
        'sections': sections,
        'tables': tables,
        'images': images,
        'code_blocks': code_blocks,
        'lists': lists,
        'definition_lists': definition_lists,
        'blocks': blocks,
        'headings': headings,
        'reading_time_minutes': reading_time_minutes,
        'reading_time_seconds': reading_time_seconds,
    }


def analyze_file(path: str) -> dict:
    """Parse a .tkst file and return its metrics dictionary."""
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    lexer = Lexer(text)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    doc = parser.parse()
    return analyze(doc)


def format_report(metrics: dict, path: str = None) -> str:
    """Format metrics into a human-readable report."""
    lines = []
    if path:
        lines.append('Tekst document statistics: %s' % path)
    else:
        lines.append('Tekst document statistics:')
    lines.append('-' * 40)
    lines.append('Words:            %d' % metrics['words'])
    lines.append('Paragraphs:       %d' % metrics['paragraphs'])
    lines.append('Sections:         %d' % metrics['sections'])
    lines.append('Tables:           %d' % metrics['tables'])
    lines.append('Images:           %d' % metrics['images'])
    lines.append('Code blocks:      %d' % metrics['code_blocks'])
    lines.append('Lists:            %d' % metrics['lists'])
    lines.append('Definition lists: %d' % metrics['definition_lists'])
    lines.append('Callouts:         %d' % metrics['blocks'])
    lines.append('Est. reading time: %d min (%d sec)' % (
        metrics['reading_time_minutes'], metrics['reading_time_seconds']))
    if metrics['headings']:
        lines.append('')
        lines.append('Sections:')
        for level, text, anchor in metrics['headings']:
            lines.append('  %s %s' % ('  ' * (level - 1), text))
    return '\n'.join(lines)


class StatsAnalyzer:
    def __init__(self, doc):
        self.doc = doc
        self.metrics = analyze(doc)

    def report(self) -> str:
        return format_report(self.metrics)
