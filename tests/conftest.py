from __future__ import annotations

from pathlib import Path

import pytest

GOOD_DESCRIPTION = (
    "Haftalık satış verisinden kısa bir rapor hazırlar. "
    "Kullanıcı satış raporu ya da haftalık özet istediğinde kullan."
)

GOOD_BODY = """# Satış Raporu

## Talimatlar

1. Veriyi oku ve haftalık toplamları çıkar.
2. Sonucu tablo ve iki cümlelik yorumla ver.
"""


def write_skill(
    parent: Path,
    name: str = "satis-raporu",
    meta: str | None = None,
    body: str = GOOD_BODY,
    files: dict[str, str] | None = None,
) -> Path:
    """Testler için elle bir skill klasörü yazar."""
    skill = parent / name
    skill.mkdir(parents=True, exist_ok=True)
    if meta is None:
        meta = f"name: {name}\ndescription: {GOOD_DESCRIPTION}\n"
    (skill / "SKILL.md").write_text(f"---\n{meta}---\n\n{body}", encoding="utf-8")
    for rel, content in (files or {}).items():
        path = skill / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return skill


@pytest.fixture
def good_skill(tmp_path: Path) -> Path:
    return write_skill(tmp_path)
