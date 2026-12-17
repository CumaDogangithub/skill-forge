"""Bir skill klasörü ya da .skill arşivi için özet bilgi."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .frontmatter import FrontmatterError, parse
from .package import PACKAGE_SUFFIX, collect_files, package_root, read_package
from .validate import SKILL_FILE, resolve_skill_dir

CHARS_PER_TOKEN = 4


@dataclass
class SkillInfo:
    source: Path
    name: Any
    description: Any
    files: list[str] = field(default_factory=list)
    total_bytes: int = 0
    body_lines: int = 0
    body_tokens: int = 0
    description_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": str(self.source),
            "name": self.name,
            "description": self.description,
            "files": self.files,
            "file_count": len(self.files),
            "total_bytes": self.total_bytes,
            "body_lines": self.body_lines,
            "body_tokens": self.body_tokens,
            "description_tokens": self.description_tokens,
        }


def estimate_tokens(text: str) -> int:
    """Kaba tahmin: yaklaşık 4 karakter = 1 token."""
    text = text.strip()
    return 0 if not text else max(1, round(len(text) / CHARS_PER_TOKEN))


def _summarize(source: Path, contents: dict[str, bytes], fallback_name: str) -> SkillInfo:
    text = contents[SKILL_FILE].decode("utf-8", errors="replace")
    try:
        document = parse(text)
        meta, body = document.meta, document.body
    except FrontmatterError:
        meta, body = {}, text
    description = meta.get("description")
    return SkillInfo(
        source=source,
        name=meta.get("name", fallback_name),
        description=description,
        files=sorted(contents),
        total_bytes=sum(len(data) for data in contents.values()),
        body_lines=len(body.strip("\n").split("\n")) if body.strip() else 0,
        body_tokens=estimate_tokens(body),
        description_tokens=estimate_tokens(description) if isinstance(description, str) else 0,
    )


def skill_info(path: str | Path) -> SkillInfo:
    path = Path(path)
    if path.is_file() and path.suffix == PACKAGE_SUFFIX:
        return _summarize(path, read_package(path), package_root(path))
    skill_dir = resolve_skill_dir(path)
    if not (skill_dir / SKILL_FILE).is_file():
        raise FileNotFoundError(f"{skill_dir} içinde {SKILL_FILE} bulunamadı")
    contents = {rel: (skill_dir / rel).read_bytes() for rel in collect_files(skill_dir)}
    return _summarize(skill_dir, contents, skill_dir.name)
