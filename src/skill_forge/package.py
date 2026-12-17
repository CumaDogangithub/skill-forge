"""Skill klasörünü tekrar üretilebilir bir .skill (zip) arşivine paketler."""

from __future__ import annotations

import fnmatch
import os
import stat
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .validate import SKILL_FILE, ValidationResult, resolve_skill_dir, validate_skill

PACKAGE_SUFFIX = ".skill"
FIXED_DATE = (1980, 1, 1, 0, 0, 0)
EXCLUDE_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".ipynb_checkpoints", ".pytest_cache"}
EXCLUDE_FILES = ("*.pyc", "*.pyo", "*.swp", ".DS_Store", "Thumbs.db", "*" + PACKAGE_SUFFIX)


class PackageError(RuntimeError):
    """Paketleme yapılamadığında fırlatılır."""

    def __init__(self, message: str, validation: ValidationResult | None = None) -> None:
        super().__init__(message)
        self.validation = validation


@dataclass
class PackageResult:
    path: Path
    name: str
    files: list[str] = field(default_factory=list)
    size: int = 0
    validation: ValidationResult | None = None


def is_excluded(rel_path: str) -> bool:
    parts = rel_path.split("/")
    if any(part in EXCLUDE_DIRS for part in parts[:-1]):
        return True
    return any(fnmatch.fnmatch(parts[-1], pattern) for pattern in EXCLUDE_FILES)


def collect_files(skill_dir: str | Path) -> list[str]:
    """Pakete girecek dosyaların sıralı, '/' ayraçlı göreli yolları."""
    skill_dir = Path(skill_dir)
    found: list[str] = []
    for current, dirs, files in os.walk(skill_dir):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        rel_dir = Path(current).relative_to(skill_dir)
        for name in files:
            rel = (rel_dir / name).as_posix()
            if not is_excluded(rel) and not (Path(current) / name).is_symlink():
                found.append(rel)
    return sorted(found)


def default_output(skill_dir: Path, name: str) -> Path:
    return skill_dir.resolve().parent / f"{name}{PACKAGE_SUFFIX}"


def build_package(
    path: str | Path,
    output: str | Path | None = None,
    force: bool = False,
    strict: bool = False,
) -> PackageResult:
    """Skill'i doğrular ve paketler; hata varsa PackageError fırlatır."""
    skill_dir = resolve_skill_dir(path)
    validation = validate_skill(skill_dir)
    if not validation.passed(strict=strict):
        kind = "uyarı" if validation.ok else "hata"
        raise PackageError(f"Doğrulama başarısız ({kind} var), paket oluşturulmadı", validation)

    name = validation.document.meta["name"]
    out = Path(output) if output else default_output(skill_dir, name)
    if out.is_dir() or str(output or "").endswith(("/", os.sep)):
        out = out / f"{name}{PACKAGE_SUFFIX}"
    if out.exists() and not force:
        raise PackageError(f"'{out}' zaten var (üzerine yazmak için --force)", validation)
    out.parent.mkdir(parents=True, exist_ok=True)

    files = collect_files(skill_dir)
    tmp = out.with_name(out.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for rel in files:
            source = skill_dir / rel
            info = zipfile.ZipInfo(f"{name}/{rel}", date_time=FIXED_DATE)
            mode = 0o755 if os.access(source, os.X_OK) else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source.read_bytes())
    os.replace(tmp, out)
    return PackageResult(path=out, name=name, files=files, size=out.stat().st_size, validation=validation)


def read_package(path: str | Path) -> dict[str, bytes]:
    """.skill arşivini okur; {göreli yol: içerik} döndürür (kök klasör adı çıkarılır)."""
    path = Path(path)
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise PackageError(f"'{path}' geçerli bir .skill arşivi değil") from exc
    with archive:
        names = [n for n in archive.namelist() if not n.endswith("/")]
        roots = {n.split("/", 1)[0] for n in names}
        if len(roots) != 1 or any("/" not in n for n in names):
            raise PackageError("Arşivde tek bir skill klasörü olmalı")
        contents: dict[str, bytes] = {}
        for entry in names:
            rel = entry.split("/", 1)[1]
            if rel.startswith("/") or ".." in rel.split("/"):
                raise PackageError(f"Arşivde güvensiz yol: {entry}")
            contents[rel] = archive.read(entry)
    if SKILL_FILE not in contents:
        raise PackageError(f"Arşivde {SKILL_FILE} yok")
    return contents


def package_root(path: str | Path) -> str:
    with zipfile.ZipFile(path) as archive:
        return archive.namelist()[0].split("/", 1)[0]


def verify_package(path: str | Path) -> ValidationResult:
    """Arşivi geçici bir klasöre açıp yeniden doğrular."""
    import tempfile

    contents = read_package(path)
    root = package_root(path)
    with tempfile.TemporaryDirectory() as tmp:
        skill_dir = Path(tmp) / root
        for rel, data in contents.items():
            target = skill_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        result = validate_skill(skill_dir)
        result.path = Path(path)
        return result
