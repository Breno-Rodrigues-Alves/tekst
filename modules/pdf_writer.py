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

"""Module 9 - Native PDF 1.4 binary engine written from scratch.

Builds a valid PDF 1.4 document using only zlib and Python byte structures.
No external libraries (reportlab, fpdf, weasyprint, ...).

Produces: header, object dictionary, page tree, standard Type1 fonts
(Helvetica, Helvetica-Bold, Helvetica-Oblique, Courier), zlib-compressed
content streams, a byte-accurate xref table and a trailer.
"""

import zlib


# A4 size in PDF points (1 point = 1/72 inch): 595 x 842 pt
A4_WIDTH = 595
A4_HEIGHT = 842


class PDFName:
    """A PDF name object (e.g. /FlateDecode, /Font, /Catalog).

    PDF names are atomic symbols starting with a slash, distinct from literal
    strings delimited by parentheses.
    """

    __slots__ = ('name',)

    def __init__(self, name: str):
        self.name = name

    def __repr__(self):
        return '/%s' % self.name


def pdf_escape_literal(text: str) -> str:
    """Escape a string for a PDF literal string delimited by parentheses."""
    out = []
    for ch in text:
        code = ord(ch)
        if ch == '\\':
            out.append('\\\\')
        elif ch == '(':
            out.append('\\(')
        elif ch == ')':
            out.append('\\)')
        elif code < 32 or code == 127:
            out.append('\\%03o' % code)
        else:
            out.append(ch)
    return ''.join(out)


def _sanitize_for_pdf(text: str) -> str:
    """Sanitize text for latin-1 PDF encoding using the renderer helper.

    Imported lazily to avoid a circular import: pdf_renderer.py imports from
    pdf_writer.py, so this is resolved only at call time (by then pdf_renderer
    is fully loaded).
    """
    from .pdf_renderer import _sanitize_pdf_text
    return _sanitize_pdf_text(text)


class PDFWriter:
    """Low-level PDF 1.4 document writer."""

    def __init__(self):
        self.objects = []            # list of (obj_num, raw_bytes)
        self.next_obj_num = 1
        self.page_refs = []          # list of indirect page obj nums
        self.font_entries = []       # list of (font_name, basefont)
        self.font_refs = {}          # font_name -> indirect obj num
        self.pages_obj_num = None
        self.root_obj_num = None

    # ------------------------------------------------------------------ #
    # Object creation
    # ------------------------------------------------------------------ #
    def _emit(self, data: bytes) -> int:
        obj_num = self.next_obj_num
        self.next_obj_num += 1
        self.objects.append((obj_num, data))
        return obj_num

    def dict_obj(self, dictionary: dict) -> int:
        """Create an indirect object from a PDF dictionary."""
        return self._emit(_sanitize_for_pdf(self._encode_dict(dictionary)).encode('latin-1'))

    def stream_obj(self, dictionary: dict, data: bytes) -> int:
        """Create an indirect stream object (zlib-compressed)."""
        compressed = zlib.compress(data)
        d = dict(dictionary)
        d['Filter'] = PDFName('FlateDecode')
        d['Length'] = len(compressed)
        header = _sanitize_for_pdf(self._encode_dict(d)).encode('latin-1')
        return self._emit(b''.join([
            header,
            b'stream\n',
            compressed,
            b'endstream\n',
        ]))

    def _encode_dict(self, dictionary: dict) -> str:
        parts = ['<<']
        for key, value in dictionary.items():
            parts.append('/%s ' % key)
            parts.append(self._encode_value(value))
            parts.append(' ')
        parts.append('>>')
        return ''.join(parts)

    def _encode_value(self, value) -> str:
        if isinstance(value, bool):
            return 'true' if value else 'false'
        # Raw numeric literal (MediaBox coordinates, Count, Length)
        if isinstance(value, (int, float)):
            return repr(value)
        if isinstance(value, str):
            return '(%s)' % pdf_escape_literal(value)
        if isinstance(value, bytes):
            return '<%s>' % value.hex()
        # PDF name object: /Name
        if isinstance(value, PDFName):
            return '/' + value.name
        # Indirect reference to another object: (num, 0) -> "num 0 R"
        if isinstance(value, tuple):
            return '%d 0 R' % value[0]
        if isinstance(value, dict):
            return self._encode_dict(value)
        if isinstance(value, list):
            return '[' + ' '.join(self._encode_value(item) for item in value) + ']'
        return '()'

    # ------------------------------------------------------------------ #
    # High-level helpers
    # ------------------------------------------------------------------ #
    def register_font(self, font_name: str, basefont: str) -> int:
        """Register a standard Type1 font. Returns the font object number."""
        if font_name in self.font_refs:
            return self.font_refs[font_name]
        self.font_entries.append((font_name, basefont))
        obj_num = self.dict_obj({
            'Type': PDFName('Font'),
            'Subtype': PDFName('Type1'),
            'BaseFont': PDFName(basefont),
            'Encoding': PDFName('WinAnsiEncoding'),
        })
        self.font_refs[font_name] = obj_num
        return obj_num

    def add_page(self, width: float = A4_WIDTH, height: float = A4_HEIGHT) -> int:
        """Append a blank page. Returns the page object number."""
        page_num = self.dict_obj({
            'Type': PDFName('Page'),
            'Parent': 0,  # patched later when the page tree is built
            'MediaBox': [0, 0, width, height],
            'Resources': None,  # patched later
            'Contents': None,   # patched later
        })
        self.page_refs.append(page_num)
        return page_num

    def set_page_content(self, page_num: int, stream_obj_num: int) -> None:
        """Link a content stream to a page (patched at write time)."""
        # Stored as a pending patch; handled in _build_pages.
        if not hasattr(self, '_content_patches'):
            self._content_patches = {}
        self._content_patches[page_num] = stream_obj_num

    def set_page_resources(self, page_num: int, resources_dict: dict) -> None:
        if not hasattr(self, '_resource_patches'):
            self._resource_patches = {}
        self._resource_patches[page_num] = resources_dict

    # ------------------------------------------------------------------ #
    # Final assembly
    # ------------------------------------------------------------------ #
    def _build_fonts_resource(self) -> dict:
        font_map = {}
        for font_name, _basefont in self.font_entries:
            obj_num = self.font_refs[font_name]
            font_map[font_name] = (obj_num, 0)
        return {
            'Type': PDFName('XObject'),  # placeholder replaced below
            'Font': font_map,
        }

    def _build_pages(self, fonts_resource_obj_num: int):
        """Build the page tree and patch each page with resources/contents."""
        kids = []
        for page_num in self.page_refs:
            kids.append(page_num)
        self.pages_obj_num = self.dict_obj({
            'Type': PDFName('Pages'),
            'Kids': [(k, 0) for k in kids],
            'Count': len(kids),
            'MediaBox': [0, 0, A4_WIDTH, A4_HEIGHT],
        })

        for page_num in self.page_refs:
            resources = self._resource_patches.get(page_num, {
                'Font': {name: (obj, 0) for name, obj in self.font_refs.items()},
            })
            contents = self._content_patches.get(page_num)
            patch = {
                'Parent': (self.pages_obj_num, 0),
                'Resources': resources,
            }
            if contents is not None:
                patch['Contents'] = (contents, 0)
            # Re-emit the page object with the patched dictionary.
            # We replace the earlier placeholder object.
            for idx, (num, _data) in enumerate(self.objects):
                if num == page_num:
                    self.objects[idx] = (page_num,
                                         _sanitize_for_pdf(self._encode_dict(patch)).encode('latin-1'))
                    break

    def _build_catalog(self) -> int:
        return self.dict_obj({
            'Type': PDFName('Catalog'),
            'Pages': (self.pages_obj_num, 0),
        })

    def write(self, path: str) -> int:
        """Assemble and write the PDF file. Returns the byte count."""
        # Register default fonts if not already registered.
        for name, basefont in (
            ('F1', 'Helvetica'),
            ('F2', 'Helvetica-Bold'),
            ('F3', 'Helvetica-Oblique'),
            ('F4', 'Courier'),
        ):
            if name not in self.font_refs:
                self.register_font(name, basefont)

        # Build resources object shared by all pages.
        fonts_resource = {
            'Type': PDFName('XObject'),
            'Font': {name: (obj, 0) for name, obj in self.font_refs.items()},
        }
        fonts_resource_obj_num = self.dict_obj(fonts_resource)

        # Ensure every page has a content stream (empty if none set).
        if not hasattr(self, '_content_patches'):
            self._content_patches = {}
        if not hasattr(self, '_resource_patches'):
            self._resource_patches = {}
        for page_num in self.page_refs:
            if page_num not in self._content_patches:
                self.set_page_content(page_num, self.stream_obj({}, b''))
            if page_num not in self._resource_patches:
                self.set_page_resources(page_num, fonts_resource)

        self._build_pages(fonts_resource_obj_num)
        self.root_obj_num = self._build_catalog()

        # Assemble the final byte stream.
        out = []
        out.append(b'%PDF-1.4\n')
        out.append(b'%Generated by Tekst PDF Writer\n')

        xref_positions = {}
        for obj_num, data in self.objects:
            xref_positions[obj_num] = len(b''.join(out))
            out.append(b'%d 0 obj\n' % obj_num)
            out.append(data)
            out.append(b'\nendobj\n')

        xref_offset = len(b''.join(out))
        out.append(b'xref\n')
        out.append(b'0 %d\n' % (len(self.objects) + 1))
        out.append(b'0000000000 65535 f \n')
        for obj_num in sorted(xref_positions):
            offset = xref_positions[obj_num]
            out.append(b'%010d 00000 n \n' % offset)

        out.append(b'trailer\n')
        out.append(b'<< /Size %d /Root %d 0 R >>\n' % (
            len(self.objects) + 1, self.root_obj_num))
        out.append(b'startxref\n')
        out.append(b'%d\n' % xref_offset)
        out.append(b'%%EOF\n')

        payload = b''.join(out)
        with open(path, 'wb') as f:
            f.write(payload)
        return len(payload)
