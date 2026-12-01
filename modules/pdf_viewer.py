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

"""Module 17 - Native Linux PDF viewer discovery and launcher.

Implements a from-scratch algorithm to detect, select, and open PDF files
in any viewer installed on any Linux distribution, using only the Python
standard library (os, shutil, subprocess, pathlib, configparser).

No external libraries are used.  The detection engine scans ``$PATH``,
standard binary directories, and ``.desktop`` files, then consults the
system's MIME association files to find the default PDF viewer.
"""

import configparser
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

# --------------------------------------------------------------------------- #
# Known PDF viewers, grouped by category.
# --------------------------------------------------------------------------- #

NATIVE_VIEWERS = ('zathura', 'mupdf', 'qpdfview', 'llpp', 'xpdf', 'gv')
DESKTOP_VIEWERS = ('okular', 'evince', 'papers', 'atril', 'xreader', 'epdfview')
BROWSER_VIEWERS = ('firefox', 'chromium', 'google-chrome', 'brave-browser', 'vivaldi')

ALL_KNOWN_VIEWERS = NATIVE_VIEWERS + DESKTOP_VIEWERS + BROWSER_VIEWERS

# Directories where .desktop files may live.
DESKTOP_DIRS = (
    '/usr/share/applications',
    os.path.expanduser('~/.local/share/applications'),
)

# Directories where viewer binaries may live (in addition to $PATH).
PATH_DIRS = (
    '/usr/bin',
    '/usr/local/bin',
    '/snap/bin',
    '/var/lib/flatpak/exports/bin',
    os.path.expanduser('~/.local/bin'),
)

_CATEGORY_ORDER = {'native': 0, 'desktop': 1, 'browser': 2}

# Visualizadores dedicados de PDF (não navegadores), em ordem de preferência.
DEDICATED_PDF_VIEWERS = frozenset(NATIVE_VIEWERS + DESKTOP_VIEWERS)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _categorize(name: str) -> str:
    """Return the category for a viewer name."""
    if name in NATIVE_VIEWERS:
        return 'native'
    if name in DESKTOP_VIEWERS:
        return 'desktop'
    if name in BROWSER_VIEWERS:
        return 'browser'
    return 'desktop'


def _strip_exec_args(exec_str: str) -> str:
    """Extract the bare executable name from a .desktop Exec field."""
    if not exec_str:
        return ''
    # Take the first token, then strip any %f / %U / %i style codes and
    # surrounding quotes.
    token = exec_str.split()[0]
    token = token.strip('"').replace('%f', '').replace('%U', '').replace('%i', '')
    token = token.replace('%F', '').replace('%u', '').replace('%c', '')
    return os.path.basename(token)


def _parse_desktop_file(desktop_path: str, skip_no_display: bool = True) -> Optional[dict]:
    """Parse a ``.desktop`` file into a dict, or return None on failure.

    If ``skip_no_display`` is True (default), entries with ``NoDisplay=true``
    are skipped — this is appropriate for user-facing discovery but not for
    default-viewer detection where we just need the Exec command.
    """
    try:
        cp = configparser.RawConfigParser()
        cp.read(desktop_path)
        if 'Desktop Entry' not in cp:
            return None
        entry = cp['Desktop Entry']
        if skip_no_display and entry.get('NoDisplay', 'false').lower() == 'true':
            return None
        if entry.get('Type', '').lower() != 'application':
            return None
        return {
            'name': entry.get('Name', '').strip(),
            'exec': entry.get('Exec', '').strip(),
            'mimetype': entry.get('MimeType', '').strip(),
            'path': desktop_path,
        }
    except Exception:  # noqa: BLE001
        return None


def _desktop_supports_pdf(desktop: dict) -> bool:
    """Return True if a parsed .desktop entry declares PDF support."""
    return 'application/pdf' in desktop.get('mimetype', '')


# --------------------------------------------------------------------------- #
# Task 1.1 - Discovery
# --------------------------------------------------------------------------- #

def discover_viewers() -> List[dict]:
    """Discover every PDF viewer installed on the system.

    Scans ``$PATH`` and standard binary directories for known viewer
    executables, then parses ``.desktop`` files (system and user) looking
    for ``MimeType=...application/pdf...`` entries to catch custom,
    Flatpak, or AppImage viewers that may not have a predictable name.

    Returns a list of dicts, each with keys:
        name      - viewer executable name (str)
        category  - 'native', 'desktop', or 'browser' (str)
        path      - absolute path to the executable or '' (str)
        source    - 'path' or 'desktop' (str)

    The list is sorted: native viewers first, then desktop, then browser.
    """
    viewers: List[dict] = []
    seen = set()

    def add_viewer(name: str, category: str, path: str, source: str) -> None:
        key = name.lower()
        if key in seen:
            return
        seen.add(key)
        viewers.append({
            'name': name,
            'category': category,
            'path': path,
            'source': source,
        })

    # --- 1. Scan PATH and standard directories for known viewers -------
    for viewer_name in ALL_KNOWN_VIEWERS:
        found_path = shutil.which(viewer_name)
        if found_path:
            add_viewer(viewer_name, _categorize(viewer_name), found_path, 'path')

    # --- 2. Parse .desktop files for PDF-supporting applications -------
    for desktop_dir in DESKTOP_DIRS:
        if not os.path.isdir(desktop_dir):
            continue
        try:
            entries = os.listdir(desktop_dir)
        except OSError:  # noqa: BLE001
            continue
        for entry in entries:
            if not entry.endswith('.desktop'):
                continue
            desktop_path = os.path.join(desktop_dir, entry)
            desktop = _parse_desktop_file(desktop_path)
            if desktop is None:
                continue
            if not _desktop_supports_pdf(desktop):
                continue
            exe = _strip_exec_args(desktop.get('exec', ''))
            if not exe:
                continue
            add_viewer(exe, _categorize(exe), exe or desktop_path, 'desktop')

    # --- 3. Sort by category, then name --------------------------------
    viewers.sort(
        key=lambda v: (_CATEGORY_ORDER.get(v['category'], 99), v['name'])
    )
    return viewers


# --------------------------------------------------------------------------- #
# Task 1.2 - Default viewer detection
# --------------------------------------------------------------------------- #

def _desktop_to_executable(desktop_file: str) -> Optional[str]:
    """Given a .desktop filename, return the executable name from its Exec= field.

    Returns None if the executable cannot be determined.
    """
    for desktop_dir in DESKTOP_DIRS:
        candidate = os.path.join(desktop_dir, desktop_file)
        if os.path.isfile(candidate):
            parsed = _parse_desktop_file(candidate, skip_no_display=False)
            if parsed:
                exe = _strip_exec_args(parsed.get('exec', ''))
                if exe:
                    return exe
            # Could not parse or no Exec — skip this entry.
    return None


def _extract_desktop_name(desktop_file: str) -> Optional[str]:
    """Given a .desktop filename, return its Name= value or None."""
    for desktop_dir in DESKTOP_DIRS:
        candidate = os.path.join(desktop_dir, desktop_file)
        if os.path.isfile(candidate):
            parsed = _parse_desktop_file(candidate, skip_no_display=False)
            if parsed and parsed.get('name'):
                return parsed['name']
            return desktop_file
    return None


def get_default_viewer() -> Optional[str]:
    """Detect the system's default PDF viewer.

    Reads ``~/.config/mimeapps.list`` and
    ``/usr/share/applications/mimeinfo.cache`` looking for the
    ``application/pdf`` association, then falls back to ``xdg-mime`` and
    finally ``xdg-open``.

    Priority: a dedicated (non-browser) PDF viewer configured in
    mimeapps.list takes precedence. If mimeapps only lists a browser
    but dedicated viewers are installed on the system, a dedicated
    viewer is preferred over the browser.

    Returns the viewer name (str) or None if nothing could be determined.
    """
    # --- 1. ~/.config/mimeapps.list -----------------------------------
    mimeapps_default = None
    mimeapps = os.path.expanduser('~/.config/mimeapps.list')
    if os.path.isfile(mimeapps):
        try:
            cp = configparser.RawConfigParser()
            cp.read(mimeapps)
            for section in cp.sections():
                if 'applications' in section.lower():
                    if 'application/pdf' in cp[section]:
                        value = cp[section]['application/pdf'].strip()
                        desktop_file = value.split(';')[0].strip()
                        if desktop_file.endswith('.desktop'):
                            exe = _desktop_to_executable(desktop_file)
                            if exe:
                                mimeapps_default = exe
                        else:
                            mimeapps_default = desktop_file
        except Exception:  # noqa: BLE001
            pass

    # If mimeapps explicitly configures a dedicated viewer, use it.
    if mimeapps_default and mimeapps_default in DEDICATED_PDF_VIEWERS:
        return mimeapps_default

    # --- 2. /usr/share/applications/mimeinfo.cache --------------------
    mimeinfo_default = None
    mimeinfo = '/usr/share/applications/mimeinfo.cache'
    if os.path.isfile(mimeinfo):
        try:
            cp = configparser.RawConfigParser()
            cp.read(mimeinfo)
            # Format A: [application/pdf] with desktop entries as keys
            if cp.has_section('application/pdf'):
                for key in cp['application/pdf']:
                    desktop_file = key.strip()
                    if desktop_file.endswith('.desktop'):
                        exe = _desktop_to_executable(desktop_file)
                        if exe:
                            mimeinfo_default = exe
                            break
            # Format B: [MIME Cache] with application/pdf=value
            if mimeinfo_default is None and cp.has_section('MIME Cache'):
                if 'application/pdf' in cp['MIME Cache']:
                    value = cp['MIME Cache']['application/pdf'].strip()
                    desktop_file = value.split(';')[0].strip()
                    if desktop_file.endswith('.desktop'):
                        exe = _desktop_to_executable(desktop_file)
                        if exe:
                            mimeinfo_default = exe
                    else:
                        mimeinfo_default = desktop_file
        except Exception:  # noqa: BLE001
            pass

    if mimeinfo_default and mimeinfo_default in DEDICATED_PDF_VIEWERS:
        return mimeinfo_default

    # --- 3. xdg-mime query default ------------------------------------
    xdg_default = None
    try:
        result = subprocess.run(
            ['xdg-mime', 'query', 'default', 'application/pdf'],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            desktop_file = result.stdout.strip()
            if desktop_file:
                if desktop_file.endswith('.desktop'):
                    exe = _desktop_to_executable(desktop_file)
                    if exe:
                        xdg_default = exe
                else:
                    xdg_default = desktop_file
    except Exception:  # noqa: BLE001
        pass

    if xdg_default and xdg_default in DEDICATED_PDF_VIEWERS:
        return xdg_default

    # --- 4. Prefer a dedicated PDF viewer detected on the system ------
    # If the configured default is a browser but dedicated viewers are
    # installed, prefer a dedicated viewer over the browser.
    detected = discover_viewers()
    for v in detected:
        if v['name'] in DEDICATED_PDF_VIEWERS:
            return v['name']

    # --- 5. Fall back to the configured default (possibly a browser) ---
    for default in (mimeapps_default, mimeinfo_default, xdg_default):
        if default:
            return default

    # --- 6. xdg-open exists as a last-resort fallback -----------------
    if shutil.which('xdg-open'):
        return 'xdg-open'

    return None


# --------------------------------------------------------------------------- #
# Task 1.3 - Async launch
# --------------------------------------------------------------------------- #

def _build_command(viewer_name: str, pdf_path: str) -> List[str]:
    """Build the command line to open ``pdf_path`` with ``viewer_name``."""
    pdf_path = os.path.abspath(pdf_path)
    return [viewer_name, pdf_path]


def open_pdf(pdf_path: str, viewer: Optional[str] = None) -> int:
    """Open a PDF file in a viewer, detached from the terminal.

    Selection order:
        1. The ``viewer`` argument (explicit user choice).
        2. The ``TEKST_PDF_VIEWER`` environment variable.
        3. The system default viewer (mimeapps.list / mimeinfo.cache).
        4. The best detected viewer from :func:`discover_viewers`.

    The viewer is launched with :func:`subprocess.Popen` using
    ``start_new_session=True`` and ``DEVNULL`` stdout/stderr so the
    terminal is not blocked and the viewer survives after the CLI exits.

    Returns:
        0 on success, 1 on failure.
    """
    pdf_path = os.path.abspath(pdf_path)

    if not os.path.isfile(pdf_path):
        print('tekst view: PDF file not found: %s' % pdf_path, file=sys.stderr)
        return 1

    # --- Choose the viewer -------------------------------------------
    chosen: Optional[str] = None

    if viewer:
        chosen = viewer
    elif os.environ.get('TEKST_PDF_VIEWER'):
        chosen = os.environ['TEKST_PDF_VIEWER']
    else:
        chosen = get_default_viewer()

    # --- Fallback to discovered viewers ------------------------------
    if not chosen:
        detected = discover_viewers()
        if detected:
            chosen = detected[0]['name']

    if not chosen:
        print('tekst view: no PDF viewer found on this system.', file=sys.stderr)
        print('tekst view: install a viewer (zathura, okular, evince, …) '
              'or set TEKST_PDF_VIEWER.', file=sys.stderr)
        return 1

    # --- Verify availability -----------------------------------------
    if not shutil.which(chosen):
        detected = discover_viewers()
        names = [v['name'] for v in detected]
        if chosen not in names:
            print('tekst view: viewer not found: %s' % chosen, file=sys.stderr)
            if detected:
                chosen = detected[0]['name']
                print('tekst view: falling back to %s' % chosen, file=sys.stderr)
            else:
                return 1

    # --- Launch asynchronously ---------------------------------------
    cmd = _build_command(chosen, pdf_path)
    try:
        subprocess.Popen(
            cmd,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print('tekst view: opened %s with %s' % (pdf_path, chosen))
        return 0
    except Exception as exc:  # noqa: BLE001
        print('tekst view: failed to launch %s: %s' % (chosen, exc),
              file=sys.stderr)
        return 1


# --------------------------------------------------------------------------- #
# Listing
# --------------------------------------------------------------------------- #

def list_viewers() -> str:
    """Return a human-readable table of all detected PDF viewers."""
    viewers = discover_viewers()
    default = get_default_viewer()

    if not viewers:
        return 'No PDF viewers detected on this system.'

    lines: List[str] = []
    lines.append('PDF Viewers Detected:')
    lines.append('')
    lines.append('  %-20s %-12s %-40s %s' % (
        'NAME', 'CATEGORY', 'PATH', 'SOURCE'))
    lines.append('  %-20s %-12s %-40s %s' % (
        '-' * 20, '-' * 12, '-' * 40, '-' * 6))

    for v in viewers:
        marker = ' *' if v['name'] == default else '  '
        lines.append('%s %-20s %-12s %-40s %s' % (
            marker, v['name'], v['category'],
            v['path'] or '', v['source']))

    if default:
        lines.append('')
        lines.append('Default viewer: %s  (* = default)' % default)
    else:
        lines.append('')
        lines.append('No default viewer configured.')

    return '\n'.join(lines)
