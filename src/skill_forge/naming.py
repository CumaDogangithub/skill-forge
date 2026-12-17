"""Skill adı kuralları ve Türkçe karakterleri sadeleştiren slug üretimi."""

from __future__ import annotations

import re
import unicodedata

MAX_NAME_LENGTH = 64
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_WORDS = ("anthropic", "claude")

_TURKISH = str.maketrans(
    {
        "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i",
        "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
    }
)


def slugify(text: str) -> str:
    """'PDF Özetleyici' gibi bir başlığı 'pdf-ozetleyici' adına çevirir."""
    text = text.translate(_TURKISH)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    if len(text) > MAX_NAME_LENGTH:
        text = text[:MAX_NAME_LENGTH].rstrip("-")
    return text


def title_from_name(name: str) -> str:
    """'pdf-ozetleyici' → 'Pdf Ozetleyici'."""
    return " ".join(part.capitalize() for part in name.split("-") if part)


def name_problems(name: str) -> list[str]:
    """Ad kurallara uymuyorsa sorunları açıklayan mesajlar döndürür."""
    problems: list[str] = []
    if not name:
        return ["ad boş olamaz"]
    if len(name) > MAX_NAME_LENGTH:
        problems.append(f"ad en fazla {MAX_NAME_LENGTH} karakter olabilir ({len(name)} karakter)")
    if not NAME_PATTERN.match(name):
        problems.append("ad yalnızca küçük harf, rakam ve tek tirelerden oluşmalı (ör. pdf-ozetleyici)")
    for word in RESERVED_WORDS:
        if word in name:
            problems.append(f"ad ayrılmış '{word}' kelimesini içeremez")
    return problems


def is_valid_name(name: str) -> bool:
    return not name_problems(name)
