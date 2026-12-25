# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import html
import re

from highlight import highlight

FENCE = "```"
HEADING_PATTERN = re.compile(r"(#{1,4}) (.+)")
BULLET_PATTERN = re.compile(r"- (.+)")
NUMBER_PATTERN = re.compile(r"\d+\. (.+)")
TABLE_DIVIDER_PATTERN = re.compile(r"\|[ :|-]+\|")
INLINE_CODE_PATTERN = re.compile(r"`([^`]+)`")
LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BOLD_PATTERN = re.compile(r"\*\*([^*]+)\*\*")
TAG_PATTERN = re.compile(r"<[^>]+>")


def render_markdown(source):
    lines = source.splitlines()
    blocks = []
    position = 0
    while position < len(lines):
        block, position = render_block(lines, position)
        blocks.append(block)
    return "\n".join(block for block in blocks if block)


def render_block(lines, position):
    line = lines[position]
    if not line.strip():
        return "", position + 1
    if line.startswith(FENCE):
        return render_fence(lines, position)
    if line.startswith(("<", "{{")):
        return take_while(lines, position, lambda text: bool(text.strip()), "\n".join)
    heading = HEADING_PATTERN.fullmatch(line)
    if heading:
        return render_heading(len(heading.group(1)), heading.group(2)), position + 1
    if line.startswith("|"):
        return take_while(lines, position, lambda text: text.startswith("|"), render_table)
    if BULLET_PATTERN.fullmatch(line):
        return take_while(lines, position, BULLET_PATTERN.fullmatch, lambda rows: render_list("ul", BULLET_PATTERN, rows))
    if NUMBER_PATTERN.fullmatch(line):
        return take_while(lines, position, NUMBER_PATTERN.fullmatch, lambda rows: render_list("ol", NUMBER_PATTERN, rows))
    if line.startswith("> "):
        return take_while(lines, position, lambda text: text.startswith("> "), render_note)
    return take_while(lines, position, lambda text: bool(text.strip()), lambda rows: f"<p>{render_inline(' '.join(rows))}</p>")


def take_while(lines, position, matches, render):
    end = position
    while end < len(lines) and matches(lines[end]):
        end += 1
    return render(lines[position:end]), end


def render_fence(lines, position):
    language = lines[position].removeprefix(FENCE).strip()
    end = lines.index(FENCE, position + 1)
    return render_code("\n".join(lines[position + 1 : end]), language), end + 1


def render_code(code, language, caption=""):
    caption_markup = f"<figcaption>{caption}</figcaption>" if caption else ""
    return (
        f'<figure class="code" data-language="{language}">{caption_markup}'
        '<button class="copy" type="button" hidden>Copy</button>'
        f'<pre tabindex="0"><code>{highlight(code, language)}</code></pre></figure>'
    )


def render_heading(level, text):
    markup = render_inline(text)
    return f'<h{level} id="{slugify(text)}">{markup}</h{level}>'


def slugify(text):
    plain_text = TAG_PATTERN.sub("", text).lower()
    return re.sub(r"[^a-z0-9]+", "-", plain_text).strip("-")


def render_table(rows):
    header, *body = [split_row(row) for row in rows if not TABLE_DIVIDER_PATTERN.fullmatch(row)]
    header_cells = "".join(f'<th scope="col">{render_inline(cell)}</th>' for cell in header)
    body_rows = "".join(f"<tr>{''.join(f'<td>{render_inline(cell)}</td>' for cell in row)}</tr>" for row in body)
    return f'<div class="table-scroll" tabindex="0"><table><thead><tr>{header_cells}</tr></thead><tbody>{body_rows}</tbody></table></div>'


def split_row(row):
    return [cell.strip() for cell in row.strip("|").split("|")]


def render_list(tag, pattern, rows):
    items = "".join(f"<li>{render_inline(pattern.fullmatch(row).group(1))}</li>" for row in rows)
    return f"<{tag}>{items}</{tag}>"


def render_note(rows):
    return f'<aside class="note"><p>{render_inline(" ".join(row.removeprefix("> ") for row in rows))}</p></aside>'


def render_inline(text):
    code_spans = []

    def store_code(match):
        code_spans.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\0{len(code_spans) - 1}\0"

    markup = html.escape(INLINE_CODE_PATTERN.sub(store_code, text), quote=False)
    markup = LINK_PATTERN.sub(render_link, markup)
    markup = BOLD_PATTERN.sub(r"<strong>\1</strong>", markup)
    return re.sub(r"\0(\d+)\0", lambda match: code_spans[int(match.group(1))], markup)


def render_link(match):
    label, target = match.groups()
    return f'<a href="{html.escape(html.unescape(target))}">{label}</a>'
