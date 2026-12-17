"""SKILL.md dosyasındaki YAML ön bilgisini (frontmatter) okuma ve yazma."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import yaml

DELIMITER = "---"


class FrontmatterError(ValueError):
    """Ön bilgi bulunamadığında ya da okunamadığında fırlatılır."""

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message)
        self.line = line


@dataclass
class SkillDocument:
    """Ayrıştırılmış bir SKILL.md: ön bilgi sözlüğü ve gövde metni."""

    meta: dict[str, Any] = field(default_factory=dict)
    body: str = ""
    body_line: int = 1

    @property
    def name(self) -> Any:
        return self.meta.get("name")

    @property
    def description(self) -> Any:
        return self.meta.get("description")


def normalize_newlines(text: str) -> str:
    text = text.lstrip("﻿")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split(text: str) -> tuple[str, str, int]:
    """Metni (ön bilgi, gövde, gövdenin başladığı satır) olarak böler."""
    text = normalize_newlines(text)
    lines = text.split("\n")
    if not lines or lines[0].strip() != DELIMITER:
        raise FrontmatterError("Dosya '---' satırıyla başlayan bir ön bilgiyle başlamalı", line=1)
    for index in range(1, len(lines)):
        if lines[index].strip() == DELIMITER:
            meta_text = "\n".join(lines[1:index])
            body = "\n".join(lines[index + 1 :])
            return meta_text, body, index + 2
    raise FrontmatterError("Ön bilgiyi kapatan '---' satırı bulunamadı", line=1)


def parse(text: str) -> SkillDocument:
    """SKILL.md metnini ayrıştırır."""
    meta_text, body, body_line = split(text)
    try:
        meta = yaml.safe_load(meta_text) if meta_text.strip() else {}
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        line = mark.line + 2 if mark is not None else None
        problem = getattr(exc, "problem", None) or str(exc)
        raise FrontmatterError(f"Ön bilgi geçerli bir YAML değil: {problem}", line=line) from exc
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        raise FrontmatterError("Ön bilgi 'anahtar: değer' biçiminde bir sözlük olmalı", line=2)
    return SkillDocument(meta=meta, body=body, body_line=body_line)


def render(meta: dict[str, Any], body: str) -> str:
    """Ön bilgi ve gövdeden SKILL.md metni üretir."""
    dumped = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=1000).rstrip("\n")
    body = body.lstrip("\n")
    if not body.endswith("\n"):
        body += "\n"
    return f"{DELIMITER}\n{dumped}\n{DELIMITER}\n\n{body}"
