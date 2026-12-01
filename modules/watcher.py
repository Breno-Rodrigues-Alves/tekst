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

"""Module 15 - Watch mode using native timestamp polling (os.stat).

Implements ``tekst watch arquivo.tkst -o saida.pdf`` (or .html/.md/.texi),
recompiling automatically whenever the source .tkst file is saved.
"""

import os
import sys
import time
from typing import Optional

from .lexer import Lexer
from .parser import Parser
from .html_renderer import render_document
from .md_renderer import render_document as render_markdown
from .texinfo_renderer import render_document as render_texinfo
from .pdf_renderer import PDFRenderer
from .pdf_writer import PDFWriter
from .pdf_viewer import open_pdf


SUPPORTED_OUTPUTS = ('html', 'md', 'texinfo', 'pdf')


def _compile(input_path: str, output_path: str, fmt: str,
             theme: str = 'light', standalone: bool = True,
             toc: bool = False) -> bool:
    """Compile a single .tkst file to the target format. Returns True on success."""
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
    except OSError as exc:
        print('tekst watch: cannot read %s: %s' % (input_path, exc),
              file=sys.stderr)
        return False

    try:
        lexer = Lexer(text)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        doc = parser.parse()
    except Exception as exc:  # noqa: BLE001
        print('tekst watch: parse error in %s: %s' % (input_path, exc),
              file=sys.stderr)
        return False

    title = doc.metadata.get('title', 'Tekst')

    try:
        if fmt == 'html':
            output = render_document(doc, title=title,
                                     standalone=standalone, theme=theme)
            if toc:
                from .toc_generator import TOCGenerator
                toc_html = TOCGenerator(doc).html()
                output = output.replace('</body>', toc_html + '</body>')
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(output)
        elif fmt == 'md':
            output = render_markdown(doc)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(output)
        elif fmt == 'texinfo':
            output = render_texinfo(doc)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(output)
        elif fmt == 'pdf':
            renderer = PDFRenderer(PDFWriter())
            renderer.render(doc, output_path)
        else:
            print('tekst watch: unsupported format %s' % fmt, file=sys.stderr)
            return False
    except Exception as exc:  # noqa: BLE001
        print('tekst watch: render error: %s' % exc, file=sys.stderr)
        return False

    return True


def watch(input_path: str, output_path: str, fmt: str = 'html',
          theme: str = 'light', standalone: bool = True,
          toc: bool = False, interval: float = 1.0,
          open_after_first_build: bool = False,
          viewer: Optional[str] = None) -> int:
    """Poll the input file for changes and recompile on each save.

    Runs until interrupted (Ctrl+C). Returns 0 on clean exit.

    If ``open_after_first_build`` is True and the format is PDF, the
    viewer is opened after the first successful build. Subsequent rebuilds
    do not reopen the viewer (most viewers auto-reload when the file
    changes on disk).
    """
    if fmt not in SUPPORTED_OUTPUTS:
        print('tekst watch: unsupported format %s' % fmt, file=sys.stderr)
        return 1

    input_path = os.path.abspath(input_path)
    if not os.path.isfile(input_path):
        print('tekst watch: input file not found: %s' % input_path,
              file=sys.stderr)
        return 1

    print('tekst watch: watching %s -> %s (format=%s)' % (
        input_path, output_path, fmt))
    print('tekst watch: press Ctrl+C to stop.')

    last_mtime = None
    viewer_opened = False

    # Initial build
    ok = _compile(input_path, output_path, fmt, theme=theme,
                  standalone=standalone, toc=toc)
    if ok:
        try:
            last_mtime = os.stat(input_path).st_mtime
        except OSError:
            last_mtime = None
        print('tekst watch: initial build complete.')
        if open_after_first_build and fmt == 'pdf' and not viewer_opened:
            open_pdf(output_path, viewer=viewer)
            viewer_opened = True

    try:
        while True:
            time.sleep(interval)
            try:
                mtime = os.stat(input_path).st_mtime
            except OSError:
                mtime = None
            if mtime is not None and mtime != last_mtime:
                last_mtime = mtime
                print('tekst watch: change detected, recompiling...')
                if _compile(input_path, output_path, fmt, theme=theme,
                            standalone=standalone, toc=toc):
                    print('tekst watch: rebuild complete.')
                else:
                    print('tekst watch: rebuild failed (see errors above).')
    except KeyboardInterrupt:
        print('\ntekst watch: stopped.')
        return 0

    return 0


class Watcher:
    """Object-oriented wrapper around the watch loop."""

    def __init__(self, input_path, output_path, fmt='html', theme='light',
                 standalone=True, toc=False, interval=1.0,
                 open_after_first_build=False, viewer=None):
        self.input_path = input_path
        self.output_path = output_path
        self.fmt = fmt
        self.theme = theme
        self.standalone = standalone
        self.toc = toc
        self.interval = interval
        self.open_after_first_build = open_after_first_build
        self.viewer = viewer

    def run(self) -> int:
        return watch(self.input_path, self.output_path, fmt=self.fmt,
                     theme=self.theme, standalone=self.standalone,
                     toc=self.toc, interval=self.interval,
                     open_after_first_build=self.open_after_first_build,
                     viewer=self.viewer)
