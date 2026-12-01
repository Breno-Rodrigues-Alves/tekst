" Tekst filetype detection for Vim and Neovim
" Author: Breno Rodrigues Alves
" License: GNU GPLv3, Copyright (C) 2026 Breno Rodrigues Alves

if exists("did_load_filetypes")
  finish
endif

au BufRead,BufNewFile *.tkst setfiletype tekst
