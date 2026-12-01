#!/usr/bin/env python3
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

"""Script to install Tekst syntax highlighting for supported editors.

Detects which editors are installed on the system and copies/installs
the syntax highlighting files to the appropriate directories.

Usage:
    python3 editors/install_syntax.py
    python3 editors/install_syntax.py --list
    python3 editors/install_syntax.py --uninstall

Supported editors:
    - VS Code (and TextMate-compatible: Sublime Text, Zed, GitHub Linguist)
    - Vim / Neovim
    - Kate / KWrite (KDE)
    - GNU Emacs
    - GNU Nano
    - Micro
    - Helix
    - Geany
    - Sublime Text

Only the Python standard library is used.
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

SCRIPT_DIR = Path(__file__).resolve().parent
EDITORS_DIR = SCRIPT_DIR
VSCODE_DIR = EDITORS_DIR / "vscode"
VIM_DIR = EDITORS_DIR / "vim"
KATE_DIR = EDITORS_DIR / "kate"
EMACS_DIR = EDITORS_DIR / "emacs"
NANO_DIR = EDITORS_DIR / "nano"
MICRO_DIR = EDITORS_DIR / "micro"
HELIX_DIR = EDITORS_DIR / "helix"
GEANY_DIR = EDITORS_DIR / "geany"
SUBLIME_DIR = EDITORS_DIR / "sublime"

HOME = Path.home()

# Editor installation paths
VSCODE_EXTENSIONS_DIR = HOME / ".vscode" / "extensions"
NVIM_CONFIG_DIR = HOME / ".config" / "nvim"
VIM_CONFIG_DIR = HOME / ".vim"
KATE_SYNTAX_DIR = HOME / ".local" / "share" / "org.kde.syntax-highlighting" / "syntax"

# GNU Emacs
EMACS_LISP_DIRS = [
    HOME / ".emacs.d" / "lisp",
    HOME / ".config" / "emacs" / "lisp",
]

# GNU Nano
NANO_SYNTAX_DIR = HOME / ".config" / "nano" / "syntax"
NANORC_FILE = HOME / ".nanorc"

# Micro
MICRO_SYNTAX_DIR = HOME / ".config" / "micro" / "syntax"

# Helix
HELIX_CONFIG_DIR = HOME / ".config" / "helix"

# Geany
GEANY_FILEDEFS_DIR = HOME / ".config" / "geany" / "filedefs"

# Sublime Text
SUBLIME_USER_DIR = HOME / ".config" / "sublime-text" / "Packages" / "User"

VSCODE_EXTENSION_NAME = "tekst-syntax-highlighting"
VSCODE_EXTENSION_DIR = VSCODE_EXTENSIONS_DIR / VSCODE_EXTENSION_NAME


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _print(msg: str) -> None:
    print(msg, flush=True)


def _ensure_dir(path: Path) -> None:
    """Create a directory if it does not exist."""
    path.mkdir(parents=True, exist_ok=True)


def _copy_file(src: Path, dst: Path) -> None:
    """Copy a file, creating parent directories as needed."""
    _ensure_dir(dst.parent)
    shutil.copy2(src, dst)


def _prompt_install(editor_name: str) -> bool:
    """Ask the user if they want to install for an editor not detected."""
    try:
        response = input(
            "Install %s syntax highlighting? (y/N): " % editor_name
        ).strip().lower()
        return response in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


def _find_first_existing(dirs):
    """Return the first existing directory from a list, else None."""
    for d in dirs:
        if d.exists():
            return d
    return None


# --------------------------------------------------------------------------- #
# Installers (existing editors)
# --------------------------------------------------------------------------- #

def install_vscode() -> bool:
    """Install VS Code syntax highlighting."""
    _print("  [VS Code] Installing syntax highlighting...")
    try:
        _ensure_dir(VSCODE_EXTENSION_DIR)

        _copy_file(VSCODE_DIR / "package.json",
                   VSCODE_EXTENSION_DIR / "package.json")

        _copy_file(VSCODE_DIR / "language-configuration.json",
                   VSCODE_EXTENSION_DIR / "language-configuration.json")

        syntax_dir = VSCODE_EXTENSION_DIR / "syntaxes"
        _ensure_dir(syntax_dir)
        _copy_file(VSCODE_DIR / "syntaxes" / "tekst.tmLanguage.json",
                   syntax_dir / "tekst.tmLanguage.json")

        _print("  [VS Code] Installed to %s" % VSCODE_EXTENSION_DIR)
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [VS Code] Failed: %s" % exc)
        return False


def install_vim() -> bool:
    """Install Vim / Neovim syntax highlighting."""
    installed = False

    # Neovim
    nvim_syntax = NVIM_CONFIG_DIR / "syntax" / "tekst.vim"
    nvim_ftdetect = NVIM_CONFIG_DIR / "ftdetect" / "tekst.vim"
    if NVIM_CONFIG_DIR.exists() or _prompt_install("Neovim"):
        try:
            _ensure_dir(NVIM_CONFIG_DIR / "syntax")
            _ensure_dir(NVIM_CONFIG_DIR / "ftdetect")
            _copy_file(VIM_DIR / "syntax" / "tekst.vim", nvim_syntax)
            _copy_file(VIM_DIR / "ftdetect" / "tekst.vim", nvim_ftdetect)
            _print("  [Neovim] Installed syntax to %s" % nvim_syntax)
            _print("  [Neovim] Installed ftdetect to %s" % nvim_ftdetect)
            installed = True
        except Exception as exc:  # noqa: BLE001
            _print("  [Neovim] Failed: %s" % exc)

    # Vim
    vim_syntax = VIM_CONFIG_DIR / "syntax" / "tekst.vim"
    vim_ftdetect = VIM_CONFIG_DIR / "ftdetect" / "tekst.vim"
    if VIM_CONFIG_DIR.exists() or _prompt_install("Vim"):
        try:
            _ensure_dir(VIM_CONFIG_DIR / "syntax")
            _ensure_dir(VIM_CONFIG_DIR / "ftdetect")
            _copy_file(VIM_DIR / "syntax" / "tekst.vim", vim_syntax)
            _copy_file(VIM_DIR / "ftdetect" / "tekst.vim", vim_ftdetect)
            _print("  [Vim] Installed syntax to %s" % vim_syntax)
            _print("  [Vim] Installed ftdetect to %s" % vim_ftdetect)
            installed = True
        except Exception as exc:  # noqa: BLE001
            _print("  [Vim] Failed: %s" % exc)

    return installed


def install_kate() -> bool:
    """Install Kate / KWrite syntax highlighting."""
    _print("  [Kate/KWrite] Installing syntax highlighting...")
    try:
        _ensure_dir(KATE_SYNTAX_DIR)
        _copy_file(KATE_DIR / "tekst.xml", KATE_SYNTAX_DIR / "tekst.xml")
        _print("  [Kate/KWrite] Installed to %s" %
               (KATE_SYNTAX_DIR / "tekst.xml"))
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [Kate/KWrite] Failed: %s" % exc)
        return False


# --------------------------------------------------------------------------- #
# Installers (new editors)
# --------------------------------------------------------------------------- #

def install_emacs() -> bool:
    """Install GNU Emacs major mode."""
    _print("  [GNU Emacs] Installing tekst-mode...")
    target_dir = _find_first_existing(EMACS_LISP_DIRS)
    if target_dir is None:
        # Default to ~/.emacs.d/lisp and create it.
        target_dir = EMACS_LISP_DIRS[0]
    try:
        _ensure_dir(target_dir)
        _copy_file(EMACS_DIR / "tekst-mode.el", target_dir / "tekst-mode.el")
        _print("  [GNU Emacs] Installed to %s" % (target_dir / "tekst-mode.el"))
        _print("  [GNU Emacs] Add to your init.el:")
        _print("    (require 'tekst-mode)")
        _print("    (add-to-list 'auto-mode-alist '(\"\\.tkst\\'\" . tekst-mode))")
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [GNU Emacs] Failed: %s" % exc)
        return False


def install_nano() -> bool:
    """Install GNU Nano syntax file and hook it into ~/.nanorc if present."""
    _print("  [GNU Nano] Installing tekst.nanorc...")
    try:
        _ensure_dir(NANO_SYNTAX_DIR)
        _copy_file(NANO_DIR / "tekst.nanorc", NANO_SYNTAX_DIR / "tekst.nanorc")
        _print("  [GNU Nano] Installed to %s" %
               (NANO_SYNTAX_DIR / "tekst.nanorc"))

        include_line = 'include "%s"' % (NANO_SYNTAX_DIR / "tekst.nanorc")

        if NANORC_FILE.exists():
            try:
                content = NANORC_FILE.read_text(encoding="utf-8")
            except Exception:  # noqa: BLE001
                content = ""
            if include_line not in content:
                _print("  [GNU Nano] Appending include to ~/.nanorc")
                with NANORC_FILE.open("a", encoding="utf-8") as f:
                    f.write("\n# Tekst syntax highlighting\n")
                    f.write(include_line + "\n")
            else:
                _print("  [GNU Nano] ~/.nanorc already includes tekst.nanorc")
        else:
            _print("  [GNU Nano] ~/.nanorc not found; add manually:")
            _print("    include %s" % NANO_SYNTAX_DIR / "tekst.nanorc")
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [GNU Nano] Failed: %s" % exc)
        return False


def install_micro() -> bool:
    """Install Micro editor syntax definition."""
    _print("  [Micro] Installing tekst.yaml...")
    try:
        _ensure_dir(MICRO_SYNTAX_DIR)
        _copy_file(MICRO_DIR / "tekst.yaml", MICRO_SYNTAX_DIR / "tekst.yaml")
        _print("  [Micro] Installed to %s" % (MICRO_SYNTAX_DIR / "tekst.yaml"))
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [Micro] Failed: %s" % exc)
        return False


def install_helix() -> bool:
    """Install Helix language configuration snippet."""
    _print("  [Helix] Installing tekst.toml snippet...")
    try:
        _ensure_dir(HELIX_CONFIG_DIR)
        dst = HELIX_CONFIG_DIR / "tekst.toml"
        _copy_file(HELIX_DIR / "tekst.toml", dst)
        _print("  [Helix] Installed to %s" % dst)
        _print("  [Helix] Merge [language.tekst] into your languages.toml")
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [Helix] Failed: %s" % exc)
        return False


def install_geany() -> bool:
    """Install Geany filetype definition."""
    _print("  [Geany] Installing filetypes.tekst.conf...")
    try:
        _ensure_dir(GEANY_FILEDEFS_DIR)
        _copy_file(GEANY_DIR / "filetypes.tekst.conf",
                   GEANY_FILEDEFS_DIR / "filetypes.tekst.conf")
        _print("  [Geany] Installed to %s" %
               (GEANY_FILEDEFS_DIR / "filetypes.tekst.conf"))
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [Geany] Failed: %s" % exc)
        return False


def install_sublime() -> bool:
    """Install Sublime Text syntax definition."""
    _print("  [Sublime Text] Installing Tekst.sublime-syntax...")
    try:
        _ensure_dir(SUBLIME_USER_DIR)
        _copy_file(SUBLIME_DIR / "Tekst.sublime-syntax",
                   SUBLIME_USER_DIR / "Tekst.sublime-syntax")
        _print("  [Sublime Text] Installed to %s" %
               (SUBLIME_USER_DIR / "Tekst.sublime-syntax"))
        return True
    except Exception as exc:  # noqa: BLE001
        _print("  [Sublime Text] Failed: %s" % exc)
        return False


# --------------------------------------------------------------------------- #
# Detection
# --------------------------------------------------------------------------- #

def _detect_vscode() -> bool:
    return VSCODE_EXTENSIONS_DIR.exists()


def _detect_neovim() -> bool:
    return NVIM_CONFIG_DIR.exists()


def _detect_vim() -> bool:
    return VIM_CONFIG_DIR.exists()


def _detect_kate() -> bool:
    return KATE_SYNTAX_DIR.exists()


def _detect_emacs() -> bool:
    return _find_first_existing(EMACS_LISP_DIRS) is not None


def _detect_nano() -> bool:
    return NANO_SYNTAX_DIR.exists()


def _detect_micro() -> bool:
    return MICRO_SYNTAX_DIR.exists()


def _detect_helix() -> bool:
    return HELIX_CONFIG_DIR.exists()


def _detect_geany() -> bool:
    return GEANY_FILEDEFS_DIR.exists()


def _detect_sublime() -> bool:
    return SUBLIME_USER_DIR.exists()


# --------------------------------------------------------------------------- #
# Uninstall
# --------------------------------------------------------------------------- #

def uninstall_all() -> None:
    """Remove Tekst syntax files from all supported editor locations."""
    removed = []

    def _remove(path: Path, label: str) -> None:
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            removed.append("%s (%s)" % (path, label))

    # VS Code extension dir
    _remove(VSCODE_EXTENSION_DIR, "VS Code")

    # Vim / Neovim syntax + ftdetect
    for p in (NVIM_CONFIG_DIR / "syntax" / "tekst.vim",
              NVIM_CONFIG_DIR / "ftdetect" / "tekst.vim",
              VIM_CONFIG_DIR / "syntax" / "tekst.vim",
              VIM_CONFIG_DIR / "ftdetect" / "tekst.vim"):
        _remove(p, "Vim/Neovim")

    # Kate
    _remove(KATE_SYNTAX_DIR / "tekst.xml", "Kate/KWrite")

    # Emacs
    for d in EMACS_LISP_DIRS:
        _remove(d / "tekst-mode.el", "GNU Emacs")

    # Nano
    _remove(NANO_SYNTAX_DIR / "tekst.nanorc", "GNU Nano")

    # Micro
    _remove(MICRO_SYNTAX_DIR / "tekst.yaml", "Micro")

    # Helix
    _remove(HELIX_CONFIG_DIR / "tekst.toml", "Helix")

    # Geany
    _remove(GEANY_FILEDEFS_DIR / "filetypes.tekst.conf", "Geany")

    # Sublime Text
    _remove(SUBLIME_USER_DIR / "Tekst.sublime-syntax", "Sublime Text")

    if removed:
        _print("Tekst syntax highlighting removed from:")
        for r in removed:
            _print("  - %s" % r)
    else:
        _print("Nothing to remove (no Tekst syntax files found).")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

# Ordered list of (editor_name, detect_fn, install_fn) for --list / install.
# Defined here (after all functions) to avoid NameError at import time.
EDITORS = [
    ("VS Code", _detect_vscode, install_vscode),
    ("Neovim", _detect_neovim, install_vim),
    ("Vim", _detect_vim, install_vim),
    ("Kate/KWrite", _detect_kate, install_kate),
    ("GNU Emacs", _detect_emacs, install_emacs),
    ("GNU Nano", _detect_nano, install_nano),
    ("Micro", _detect_micro, install_micro),
    ("Helix", _detect_helix, install_helix),
    ("Geany", _detect_geany, install_geany),
    ("Sublime Text", _detect_sublime, install_sublime),
]


def print_list() -> int:
    """Print supported editors and which are detected on this system."""
    _print("Tekst Syntax Highlighting - Supported Editors")
    _print("=" * 50)
    _print("")
    for name, detect_fn, _install_fn in EDITORS:
        detected = detect_fn()
        _print("  %-18s %s" % (name, "detected" if detected else "not detected"))
    _print("")
    _print("Syntax files available in: %s" % EDITORS_DIR)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Install Tekst syntax highlighting for supported editors.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list supported editors and show which are detected",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="remove Tekst syntax files from all supported editor locations",
    )
    args = parser.parse_args(argv)

    if args.list:
        return print_list()

    if args.uninstall:
        uninstall_all()
        return 0

    _print("Tekst Syntax Highlighting Installer")
    _print("=" * 40)
    _print("")

    results = {}

    for name, detect_fn, install_fn in EDITORS:
        if detect_fn():
            results[name] = install_fn()
        else:
            _print("  [%s] Not detected." % name)
            if _prompt_install(name):
                results[name] = install_fn()
            else:
                _print("  [%s] Skipped." % name)
                results[name] = False

    _print("")
    _print("=" * 40)
    _print("Installation summary:")
    for editor, success in results.items():
        status = "OK" if success else "SKIPPED/FAILED"
        _print("  %-15s %s" % (editor, status))

    if any(results.values()):
        _print("")
        _print("Syntax highlighting installed successfully!")
        _print("Restart your editor to see Tekst (.tkst) highlighting.")
        return 0
    else:
        _print("")
        _print("No editors were configured. Install manually by copying")
        _print("the files from editors/ to your editor's syntax directory.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
