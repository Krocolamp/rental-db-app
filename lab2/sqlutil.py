"""Розбиття SQL-скрипту на окремі команди з урахуванням doller-quoting.

Простий поділ за символом «;» непридатний для скриптів, що містять тіла
функцій PL/pgSQL: усередині конструкції $$ ... $$ крапка з комою є
звичайним символом. Ця функція відстежує рядкові літерали, коментарі
та долар-лапки з довільним тегом.
"""
from __future__ import annotations

import re

_DOLLAR = re.compile(r"\$[A-Za-z_][A-Za-z_0-9]*\$|\$\$")


def split_sql(script: str) -> list[str]:
    statements: list[str] = []
    buf: list[str] = []
    i, n = 0, len(script)
    in_single = False
    in_line_comment = False
    in_block_comment = False
    dollar_tag: str | None = None

    while i < n:
        ch = script[i]
        nxt = script[i + 1] if i + 1 < n else ""

        if in_line_comment:
            buf.append(ch)
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if in_block_comment:
            buf.append(ch)
            if ch == "*" and nxt == "/":
                buf.append(nxt); i += 2; in_block_comment = False
                continue
            i += 1
            continue

        if dollar_tag is not None:
            if script.startswith(dollar_tag, i):
                buf.append(dollar_tag); i += len(dollar_tag); dollar_tag = None
                continue
            buf.append(ch); i += 1
            continue

        if in_single:
            buf.append(ch)
            if ch == "'":
                if nxt == "'":
                    buf.append(nxt); i += 2
                    continue
                in_single = False
            i += 1
            continue

        # поза літералами й коментарями
        if ch == "-" and nxt == "-":
            in_line_comment = True; buf.append(ch); i += 1
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True; buf.append(ch); i += 1
            continue
        if ch == "'":
            in_single = True; buf.append(ch); i += 1
            continue
        if ch == "$":
            m = _DOLLAR.match(script, i)
            if m:
                dollar_tag = m.group(0)
                buf.append(dollar_tag); i += len(dollar_tag)
                continue
        if ch == ";":
            stmt = "".join(buf).strip()
            if _meaningful(stmt):
                statements.append(stmt)
            buf = []; i += 1
            continue

        buf.append(ch); i += 1

    tail = "".join(buf).strip()
    if _meaningful(tail):
        statements.append(tail)
    return statements


def _meaningful(stmt: str) -> bool:
    """Чи містить команда щось, крім коментарів і пробілів."""
    body = re.sub(r"--[^\n]*", "", stmt)
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return bool(body.strip())
