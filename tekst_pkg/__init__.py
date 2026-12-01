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

"""Tekst package shim for pip/PyPI installation.

This package re-exports the :func:`main` entry point from the
``modules.cli`` module (the 21-module Tekst compiler) so that the
``tekst`` console script registered in ``pyproject.toml`` works after
``pip install .`` or ``pip install -e .``.

The ``modules/`` package is shipped alongside this shim (both are
discovered by setuptools via ``[tool.setuptools.packages.find]``), so
``from modules.cli import main`` resolves without duplicating or moving
any of the 21 existing modules.
"""

from modules.cli import main  # noqa: E402

__all__ = ["main"]
