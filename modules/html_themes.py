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

"""Module 14 - Collection of embedded CSS themes for HTML output.

Themes: default, dark, academic, terminal. Selectable via ``--theme``.
"""

# Base reset / typography shared by all themes.
BASE_CSS = """
:root {
  --font: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto,
          Helvetica, Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, monospace;
}
* { box-sizing: border-box; }
body {
  font-family: var(--font);
  max-width: 800px; margin: 40px auto; padding: 0 20px;
  line-height: 1.6;
}
h1, h2, h3 { margin-top: 1.6rem; }
h1 { font-size: 2rem; border-bottom: 2px solid var(--border);
     padding-bottom: 0.4rem; }
h2 { font-size: 1.5rem; }
h3 { font-size: 1.25rem; }
a { color: var(--accent); text-decoration: underline; }
p { margin: 1rem 0; }
b { font-weight: 700; }
i { font-style: italic; }
code { background: var(--code-bg); padding: 0.15em 0.35em;
       border-radius: 3px; font-family: var(--mono); font-size: 0.9em; }
pre { background: var(--code-bg); padding: 1rem; border-radius: 6px;
      overflow-x: auto; }
pre code { background: transparent; padding: 0; }
kbd {
  background: #eee; border: 1px solid #bbb; border-radius: 4px;
  padding: 0.1em 0.4em; font-family: var(--mono); font-size: 0.85em;
}
var { color: #b00020; font-style: italic; }
ul, ol { margin: 1rem 0 1rem 1.5rem; }
li { margin: 0.35rem 0; }
dl { margin: 1rem 0; }
dt { font-weight: 700; margin: 0.8rem 0 0.2rem 0; }
dd { margin: 0 0 0.8rem 1.2rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { border: 1px solid var(--border); padding: 0.5rem 0.75rem;
         text-align: left; }
th { background: #f4f6f8; font-weight: 700; }
figure { margin: 1rem 0; text-align: center; }
figure img { max-width: 100%; height: auto; border-radius: 6px; }
figcaption { margin-top: 0.4rem; font-size: 0.9em; color: var(--muted); }
.block { padding: 0.8rem 1rem; border-left: 4px solid;
         border-radius: 0 6px 6px 0; margin: 1rem 0; }
blockquote { margin: 0; padding: 0; }
.toc { margin: 2rem 0; padding: 1rem; background: var(--code-bg);
       border-radius: 6px; }
.toc h2 { margin-top: 0; font-size: 1.25rem; }
.toc ul { list-style: none; padding-left: 0; margin: 0.5rem 0 0 0; }
.toc li { margin: 0.25rem 0; padding-left: 1rem; }
.toc li ul { margin-top: 0.25rem; }
"""

THEMES = {
    'default': """
:root {
  --bg: #ffffff; --fg: #1a1a1a; --muted: #555555;
  --border: #cccccc; --code-bg: #f6f8fa; --accent: #2563eb;
  --note-bg: #e7f3ff; --note-border: #2563eb;
  --warn-bg: #fffbeb; --warn-border: #d97706;
  --quote-bg: #f1f5f9; --quote-border: #64748b;
}
body { color: var(--fg); background: var(--bg); }
.block-note { background: var(--note-bg); border-left-color: var(--note-border); }
.block-warn { background: var(--warn-bg); border-left-color: var(--warn-border); }
.block-quote { background: var(--quote-bg); border-left-color: var(--quote-border); }
""",
    'dark': """
:root {
  --bg: #0f172a; --fg: #e2e8f0; --muted: #94a3b8;
  --border: #334155; --code-bg: #1e293b; --accent: #60a5fa;
  --note-bg: #1e3a5c; --note-border: #60a5fa;
  --warn-bg: #451a03; --warn-border: #fbbf24;
  --quote-bg: #1e293b; --quote-border: #64748b;
}
body { color: var(--fg); background: var(--bg); }
body.dark table th { background: #334155; }
body.dark .block-note { background: var(--note-bg); }
body.dark .block-warn { background: var(--warn-bg); }
body.dark .block-quote { background: var(--quote-bg); }
body.dark code, body.dark pre { background: #0f172a; }
""",
    'academic': """
:root {
  --bg: #fafafa; --fg: #222222; --muted: #555555;
  --border: #bbbbbb; --code-bg: #eeeeee; --accent: #1a3a5c;
  --note-bg: #eef2f7; --note-border: #1a3a5c;
  --warn-bg: #fdf3e3; --warn-border: #b45309;
  --quote-bg: #f5f5f5; --quote-border: #777777;
}
body { color: var(--fg); background: var(--bg); font-family: serif; }
h1, h2, h3 { font-family: serif; border-bottom-color: var(--border); }
blockquote { font-style: italic; }
.block-note { background: var(--note-bg); border-left-color: var(--note-border); }
.block-warn { background: var(--warn-bg); border-left-color: var(--warn-border); }
.block-quote { background: var(--quote-bg); border-left-color: var(--quote-border); }
""",
    'terminal': """
:root {
  --bg: #1e1e1e; --fg: #d4d4d4; --muted: #858585;
  --border: #333333; --code-bg: #252526; --accent: #569cd6;
  --note-bg: #252526; --note-border: #569cd6;
  --warn-bg: #252526; --warn-border: #ce9178;
  --quote-bg: #252526; --quote-border: #6a9955;
}
body { color: var(--fg); background: var(--bg); font-family: var(--mono); }
a { color: var(--accent); text-decoration: none; border-bottom: 1px solid var(--accent); }
code { background: transparent; padding: 0; }
pre { background: transparent; padding: 0; }
kbd { background: #333333; border: 1px solid #555555; color: var(--fg); }
.block { background: #252526; border-left-color: var(--accent); }
.block-note { border-left-color: var(--note-border); }
.block-warn { border-left-color: var(--warn-border); }
.block-quote { border-left-color: var(--quote-border); }
""",
}


def get_theme(theme_name: str = 'default') -> str:
    """Return the full CSS for a given theme (BASE_CSS + theme overrides)."""
    overrides = THEMES.get(theme_name, THEMES['default'])
    return BASE_CSS + overrides
