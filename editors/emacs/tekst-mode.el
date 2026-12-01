;; tekst-mode.el --- Major mode for editing Tekst (.tkst) markup files
;;
;; Author: Breno Rodrigues Alves
;; License: GNU GPLv3, Copyright (C) 2026 Breno Rodrigues Alves
;;
;; This file is part of Tekst.
;;
;; Tekst is free software: you can redistribute it and/or modify
;; it under the terms of the GNU General Public License as published by
;; the Free Software Foundation, either version 3 of the License, or
;; (at your option) any later version.
;;
;; Tekst is distributed in the hope that it will be useful,
;; but WITHOUT ANY WARRANTY; without even the implied warranty of
;; MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
;; GNU General Public License for more details.
;;
;; You should have received a copy of the GNU General Public License
;; along with this program.  If not, see <https://www.gnu.org/licenses/>.

;;; Commentary:

;; Major mode for editing Tekst (.tkst) markup documents.
;;
;; Covers: metadata (: key: value), headings (= / == / ===),
;; semantic blocks (! note / ! warn / ! quote), lists (- / #),
;; definition terms (?), tables (| ... |), images (@ ...),
;; fenced code blocks (``` ... ```), inline *bold*, /italic/,
;; `code`, [Key], <var>, and [text](url) links.

;;; Code:

(require 'cl-lib)
(require 'font-core)

(defgroup tekst nil
  "Major mode for editing Tekst (.tkst) markup files."
  :group 'languages
  :version "1.0.0")

(defvar tekst-mode-syntax-table nil
  "Syntax table for `tekst-mode'.")

(unless tekst-mode-syntax-table
  (setq tekst-mode-syntax-table (make-syntax-table))
  (modify-syntax-entry ?\" "\"" tekst-mode-syntax-table)
  (modify-syntax-entry ?| "." tekst-mode-syntax-table)
  (modify-syntax-entry ?_ "_" tekst-mode-syntax-table)
  (modify-syntax-entry ?* "." tekst-mode-syntax-table)
  (modify-syntax-entry ?/ "." tekst-mode-syntax-table)
  (modify-syntax-entry ?` "." tekst-mode-syntax-table))

(defvar tekst-mode-font-lock-keywords nil
  "Font-lock highlighting rules for `tekst-mode'.")

(setq tekst-mode-font-lock-keywords
      (list
       ;; --- Metadata lines (: key: value) ---
       '("^\\(:\\)\\(\\s-*\\)\\(\\sw+\\)\\(\\s-*:\\)"
         (1 font-lock-preprocessor-face)
         (3 font-lock-type-face))
       ;; --- Headings (=, ==, ===) ---
       '("^\\(===\\)\\(\\s-+\\)" 1 font-lock-function-name-face)
       '("^\\(==\\)\\(\\s-+\\)" 1 font-lock-function-name-face)
       '("^\\(=\\)\\(\\s-+\\)" 1 font-lock-function-name-face)
       ;; --- Semantic blocks (! note, ! warn, ! quote) ---
       '("^!\\(\\s-+\\)\\(\\sw+\\)" 2 font-lock-keyword-face)
       ;; --- Lists (- item, # item) ---
       '("^\\(\\s-*\\)\\([-#]\\)\\(\\s-+\\)" 2 font-lock-comment-face)
       ;; --- Definition terms (? Term) ---
       '("^\\(\\s-*\\)\\(?\\)\\(\\s-+\\)" 2 font-lock-function-name-face)
       ;; --- Tables (| col1 | col2) ---
       '("^|" font-lock-preprocessor-face)
       '("\\||" font-lock-preprocessor-face)
       ;; --- Images (@ path "caption" {attrs}) ---
       '("^@\\(\\s-+\\)\\(\\S+\\)" 2 font-lock-string-face)
       '("\"[^\"]*\"" font-lock-string-face)
       '("{[^}]*}" font-lock-string-face)
       ;; --- Fenced code blocks (```lang ... ```) ---
       '("^```\\(\\w*\\)" 1 font-lock-builtin-face)
       '("^```$" font-lock-builtin-face)
       ;; --- Inline: *bold*, /italic/, `code* ---
       '("\\*[^*]+\\*" font-lock-bold-face)
       '("/[^/]+/" font-lock-italic-face)
       '("`[^`]+`" font-lock-doc-face)
       ;; --- Inline: [Key], <var>, [text](url) ---
       '("\\[[^]]+\\]" font-lock-constant-face)
       '("<[^>]+>" font-lock-variable-name-face)
       '("\\[[^]]+\\]([^)]*)" font-lock-link-face)
       ;; --- Escapes (\*, \/, \[, \<) ---
       '("\\\\\\[*\\/\\[\\<]" font-lock-warning-face)))

(defvar tekst-mode-abbrev-table nil
  "Abbrev table for `tekst-mode'.")
(unless tekst-mode-abbrev-table
  (setq tekst-mode-abbrev-table (make-abbrev-table)))

(defun tekst-mode ()
  "Major mode for editing Tekst (.tkst) markup files.

This mode provides font-lock highlighting for the Tekst markup syntax:
metadata, headings, semantic blocks, lists, tables, images, code blocks
and inline formatting (bold, italic, code, keycaps, variables, links).

Entries in `auto-mode-alist' are set up automatically so that files with
the `.tkst' extension open in this mode."
  (interactive)
  (kill-all-local-variables)
  (use-local-map text-mode-map)
  (set-syntax-table tekst-mode-syntax-table)
  (setq-local mode-name "Tekst")
  (setq-local comment-start "")
  (setq-local comment-end "")
  (setq-local indent-line-function 'indent-relative)
  (setq-local font-lock-defaults
              '(tekst-mode-font-lock-keywords t))
  (run-hooks 'tekst-mode-hook))

(provide 'tekst-mode)

;;; Setup auto-mode-alist so .tkst files open in tekst-mode.
(add-to-list 'auto-mode-alist '("\\.tkst\\'" . tekst-mode))

;;; tekst-mode.el ends here
