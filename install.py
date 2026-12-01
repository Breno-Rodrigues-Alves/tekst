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
"""Root Tekst script: installs dependencies, compiles bytecode and installs Tekst on Linux.

Uses only the Python standard library (os, sys, subprocess, shutil, pathlib, compileall).
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path
import compileall
import pwd

MIN_PYTHON = (3, 10)
PROJECT_NAME = "tekst"
LIB_SUBDIR = Path("lib") / PROJECT_NAME
BIN_NAME = PROJECT_NAME


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def is_root() -> bool:
    try:
        return os.geteuid() == 0
    except AttributeError:
        return False


def python_version_ok() -> bool:
    return sys.version_info >= MIN_PYTHON


def detect_package_manager() -> str:
    """Detects the system package manager (only to verify base python3 integrity)."""
    for mgr in ("apt-get", "dnf", "pacman", "zypper", "apk"):
        if shutil.which(mgr):
            return mgr
    return ""


def ensure_base_python() -> None:
    """Ensures the base python3 is intact, without relying on external pip packages."""
    mgr = detect_package_manager()
    if not shutil.which("python3"):
        msg = "Error: python3 not found on the system."
        if mgr:
            msg += " Detected package manager: %s." % mgr
        print(msg, file=sys.stderr)
        sys.exit(1)
    if not python_version_ok():
        print("Error: Python %d.%d+ is required (current: %d.%d)." % (
            MIN_PYTHON[0], MIN_PYTHON[1],
            sys.version_info.major, sys.version_info.minor), file=sys.stderr)
        sys.exit(1)


def reexec_with_sudo() -> None:
    """Re-executes this script with sudo (when not root and --user not given)."""
    args = [a for a in sys.argv[1:] if a != "--user"]
    install_path = os.path.abspath(__file__)
    try:
        os.execvp("sudo", ["sudo", "python3", install_path] + args)
    except FileNotFoundError:
        print("Error: sudo not available and you are not root. Use --user to install locally.",
              file=sys.stderr)
        sys.exit(1)


def install_paths(user: bool):
    if user:
        base = _resolve_home() / ".local"
    else:
        base = Path("/usr/local")
    # .../<base>/tekst/  (contains the modules/ folder directly)
    lib_dir = base / LIB_SUBDIR
    bin_dir = base / "bin"
    return base, lib_dir, bin_dir


def _resolve_home() -> Path:
    """Resolve the home directory for user installs.

    When running as root via sudo with SUDO_USER set and --user flag,
    resolve the real user's home directory instead of /root.
    """
    if os.geteuid() == 0 and os.environ.get("SUDO_USER"):
        try:
            return Path(pwd.getpwnam(os.environ["SUDO_USER"]).pw_dir)
        except KeyError:
            pass
    return Path.home()


def do_install(user: bool, uninstall: bool = False) -> None:
    base, lib_dir, bin_dir = install_paths(user)

    if uninstall:
        do_uninstall(base, bin_dir)
        return

    project_root = Path(__file__).resolve().parent

    # Environment checks
    if not is_linux():
        print("Error: this installer supports only Linux.", file=sys.stderr)
        sys.exit(1)
    ensure_base_python()

    # Copy modules/ to destination
    src_modules = project_root / "modules"
    if not src_modules.is_dir():
        print("Error: modules/ folder not found in %s" % project_root, file=sys.stderr)
        sys.exit(1)

    lib_dir.mkdir(parents=True, exist_ok=True)
    dest_modules = lib_dir / "modules"
    if dest_modules.exists():
        shutil.rmtree(dest_modules)
    shutil.copytree(src_modules, dest_modules)

    # Compile optimized bytecode (.pyc)
    compileall.compile_dir(str(dest_modules), optimize=2, quiet=True)

    # Create executable in PATH
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe_path = bin_dir / BIN_NAME
    lib_str = str(lib_dir)
    exe_content = (
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "sys.path.insert(0, %r)\n"
        "from modules.cli import main\n"
        "sys.exit(main())\n" % lib_str
    )
    exe_path.write_text(exe_content, encoding="utf-8")
    os.chmod(exe_path, 0o755)

    mode = "user (~/.local)" if user else "system (/usr/local)"
    print("Tekst installed successfully in %s." % mode)
    print("Executable: %s" % exe_path)
    print("Library: %s" % dest_modules)


def do_uninstall(base: Path, bin_dir: Path) -> None:
    removed = []
    lib_dir = base / LIB_SUBDIR
    if lib_dir.exists():
        shutil.rmtree(lib_dir)
        removed.append(str(lib_dir))
    exe_path = bin_dir / BIN_NAME
    if exe_path.exists():
        exe_path.unlink()
        removed.append(str(exe_path))
    if removed:
        print("Tekst removed successfully:")
        for r in removed:
            print("  - %s" % r)
    else:
        print("Nothing to remove (Tekst was not installed here).")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    uninstall = "--uninstall" in argv
    user = "--user" in argv

    if uninstall:
        if user:
            base, _, bin_dir = install_paths(True)
            do_uninstall(base, bin_dir)
        else:
            # Uninstall from both common locations for complete removal
            for user_flag in (False, True):
                base, _, bin_dir = install_paths(user_flag)
                do_uninstall(base, bin_dir)
        return 0

    if not is_root() and not user:
        reexec_with_sudo()
        return 0

    do_install(user=user)
    return 0


if __name__ == "__main__":
    sys.exit(main())
