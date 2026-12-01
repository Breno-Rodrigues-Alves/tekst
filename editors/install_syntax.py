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

Supported editors:
    - VS Code (and TextMate-compatible: Sublime Text, Zed, GitHub Linguist)
    - Vim / Neovim
    - Kate / KWrite (KDE)

Only the Python standard library is used.
"""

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

HOME = Path.home()

# Editor installation paths
VSCODE_EXTENSIONS_DIR = HOME / ".vscode" / "extensions"
NVIM_CONFIG_DIR = HOME / ".config" / "nvim"
VIM_CONFIG_DIR = HOME / ".vim"
KATE_SYNTAX_DIR = HOME / ".local" / "share" / "org.kde.syntax-highlighting" / "syntax"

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


# --------------------------------------------------------------------------- #
# Installers
# --------------------------------------------------------------------------- #

def install_vscode() -> bool:
    """Install VS Code syntax highlighting."""
    _print("  [VS Code] Installing syntax highlighting...")
    try:
        _ensure_dir(VSCODE_EXTENSION_DIR)

        # Copy package.json
        _copy_file(VSCODE_DIR / "package.json",
                   VSCODE_EXTENSION_DIR / "package.json")

        # Copy language-configuration.json
        _copy_file(VSCODE_DIR / "language-configuration.json",
                   VSCODE_EXTENSION_DIR / "language-configuration.json")

        # Copy syntax grammar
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


def _prompt_install(editor_name: str) -> bool:
    """Ask the user if they want to install for an editor not detected."""
    try:
        response = input(
            "Install %s syntax highlighting? (y/N): " % editor_name
        ).strip().lower()
        return response in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


# --------------------------------------------------------------------------- #
# Detection
# --------------------------------------------------------------------------- #

def _detect_vscode() -> bool:
    """Return True if VS Code extensions directory exists."""
    return VSCODE_EXTENSIONS_DIR.exists()


def _detect_neovim() -> bool:
    """Return True if Neovim config directory exists."""
    return NVIM_CONFIG_DIR.exists()


def _detect_vim() -> bool:
    """Return True if Vim config directory exists."""
    return VIM_CONFIG_DIR.exists()


def _detect_kate() -> bool:
    """Return True if KDE syntax-highlighting directory exists."""
    return KATE_SYNTAX_DIR.exists()


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main() -> int:
    _print("Tekst Syntax Highlighting Installer")
    _print("=" * 40)
    _print("")

    results = {}

    # --- VS Code ---
    if _detect_vscode():
        results["VS Code"] = install_vscode()
    else:
        _print("  [VS Code] Not detected (no ~/.vscode/extensions).")
        if _prompt_install("VS Code"):
            results["VS Code"] = install_vscode()
        else:
            _print("  [VS Code] Skipped.")
            results["VS Code"] = False

    # --- Neovim ---
    if _detect_neovim():
        results["Neovim"] = install_vim()
    else:
        _print("  [Neovim] Not detected (no ~/.config/nvim).")

    # --- Vim ---
    if _detect_vim():
        results["Vim"] = install_vim()
    else:
        _print("  [Vim] Not detected (no ~/.vim).")

    # --- Kate / KWrite ---
    if _detect_kate():
        results["Kate/KWrite"] = install_kate()
    else:
        _print("  [Kate/KWrite] Not detected "
               "(no ~/.local/share/org.kde.syntax-highlighting/syntax).")
        if _prompt_install("Kate/KWrite"):
            results["Kate/KWrite"] = install_kate()
        else:
            _print("  [Kate/KWrite] Skipped.")
            results["Kate/KWrite"] = False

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
