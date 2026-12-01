" Tekst syntax highlighting for Vim and Neovim
" Author: Breno Rodrigues Alves
" License: GNU GPLv3, Copyright (C) 2026 Breno Rodrigues Alves

if exists("b:current_syntax")
  finish
endif

" Metadata lines (: key: value)
syn match tekstMetadata /^:\s*\zs[a-zA-Z_][a-zA-Z0-9_]*\ze\s*:/ containedin=ALL
syn match tekstMetadataKey /:\s*\zs[a-zA-Z_][a-zA-Z0-9_]*\ze\s*:/ contained contains=tekstMetadataValue
syn match tekstMetadataValue /:\s*\zs.*\ze$/ contained

" Headings
syn match tekstHeading1 /^=\s\+.*$/ contained contains=tekstTitle
syn match tekstHeading2 /^==\s\+.*$/ contained contains=tekstTitle
syn match tekstHeading3 /^===\s\+.*$/ contained contains=tekstTitle
syn match tekstTitle /=\s\+.*$/ contained

" Semantic blocks
syn match tekstBlock /^!\s\+\(note\|warn\|quote\)\s/ contained
syn match tekstBlockType /note\|warn\|quote/ contained

" Lists
syn match tekstListMarker /^\s*[-#]\s\+/ contained
syn match tekstListOrdered /^\s*#\s\+/ contained
syn match tekstListUnordered /^\s*-\s\+/ contained

" Definition terms
syn match tekstDefTerm /^\s*\?\s\+.*$/ contained

" Tables
syn match tekstTableRow /^\s*|.*|$/ contained
syn match tekstTableCell /|/ contained

" Images
syn match tekstImage /^@\s\+.\+/ contained

" Code blocks
syn region tekstCodeBlock start=/^```/ end=/^```/ contained contains=textextraCodeLang
syn match tekstCodeLang /```\zs\w\+\ze/ contained

" Inline formatting
syn match tekstBold /\*\zs.\{-}\ze\*/ contained
syn match tekstItalic /\/\zs.\{-}\ze\// contained
syn match tekstCode /`\zs.\{-}\ze`/ contained
syn match tekstKeycap /\[\zs.\{-}\ze\]/ contained
syn match tekstVariable /<\zs.\{-}\ze>/ contained
syn match tekstLink /\[\zs.\{-}\ze\](/ contained
syn match tekstRef /\[\zs.\{-}\ze\](#/ contained

" Escapes
syn match tekstEscape /\\[*\/\[<]/ contained

" Highlighting
highlight default link tekstMetadata Keyword
highlight default link tekstMetadataKey Type
highlight default link tekstMetadataValue String
highlight default link tekstHeading1 Title
highlight default link tekstHeading2 Title
highlight default link tekstHeading3 Title
highlight default link tekstTitle Title
highlight default link tekstBlock Special
highlight default link tekstBlockType Special
highlight default link tekstListMarker Special
highlight default link tekstListOrdered Special
highlight default link tekstListUnordered Special
highlight default link tekstDefTerm Function
highlight default link tekstTableRow Special
highlight default link tekstTableCell Special
highlight default link tekstImage Special
highlight default link tekstCodeBlock Special
highlight default link tekstCodeLang Type
highlight default link tekstBold Bold
highlight default link tekstItalic Italic
highlight default link tekstCode Special
highlight default link tekstKeycap Special
highlight default link tekstVariable Identifier
highlight default link tekstLink Underlined
highlight default link tekstRef Underlined
highlight default link tekstEscape Special

" Syntax clusters for containing other syntax
syn cluster tekstInline add=tekstBold,tekstItalic,tekstCode,tekstKeycap,tekstVariable,tekstLink,tekstRef,tekstEscape

" Apply syntax to file
syn include @TekstInline syntax/tekst.vim

let b:current_syntax = "tekst"
