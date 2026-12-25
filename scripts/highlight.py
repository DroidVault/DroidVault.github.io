# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import html
import re

KOTLIN_KEYWORDS = (
    "as|break|by|catch|class|companion|const|data|do|else|enum|false|finally|for|fun|if|import|in|init|interface|"
    "internal|is|null|object|override|package|private|return|sealed|super|suspend|this|throw|true|try|val|var|when|while"
)
TOKEN_RULES = {
    "kotlin": [
        ("comment", r"//[^\n]*"),
        ("string", r'"(?:\\.|[^"\\\n])*"'),
        ("annotation", r"@[\w:.]+"),
        ("keyword", rf"\b(?:{KOTLIN_KEYWORDS})\b"),
        ("type", r"\b[A-Z][a-zA-Z0-9]*[a-z][a-zA-Z0-9]*\b"),
        ("number", r"\b\d[\d_.]*[fL]?\b"),
    ],
    "toml": [
        ("comment", r"#[^\n]*"),
        ("keyword", r"(?m:^\[[^\]\n]+\])"),
        ("type", r"(?m:^[\w.\"]+(?=\s*=))"),
        ("string", r'"(?:\\.|[^"\\\n])*"'),
        ("number", r"\b(?:\d+|true|false)\b"),
    ],
    "shell": [
        ("comment", r"(?m:^#[^\n]*)"),
        ("string", r"'[^'\n]*'|\"[^\"\n]*\""),
        ("keyword", r"(?m:^(?:[A-Z_]+=\S+ )?[\w./-]+)"),
        ("annotation", r"(?<=\s)--?[a-zA-Z][\w-]*"),
    ],
}


def highlight(code, language):
    rules = TOKEN_RULES.get(language)
    if not rules:
        return html.escape(code)
    pattern = re.compile("|".join(f"(?P<{name}>{expression})" for name, expression in rules))
    pieces = []
    position = 0
    for match in pattern.finditer(code):
        pieces.append(html.escape(code[position : match.start()]))
        pieces.append(f'<span class="token-{match.lastgroup}">{html.escape(match.group())}</span>')
        position = match.end()
    return "".join([*pieces, html.escape(code[position:])])
