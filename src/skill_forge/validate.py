"""Bir skill klasörünü ve SKILL.md dosyasını kurallara göre denetler."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import os
from pathlib import Path
import re
from typing import Any

from .frontmatter import FrontmatterError, SkillDocument, parse
from .naming import name_problems

SKILL_FILE = "SKILL.md"
MAX_DESCRIPTION_LENGTH = 1024
MIN_DESCRIPTION_LENGTH = 40
ALLOWED_KEYS = ("name", "description", "license", "allowed-tools", "metadata", "compatibility")
MAX_BODY_LINES = 500
PLACEHOLDER = "TODO"
MAX_FILE_BYTES = 5 * 1024 * 1024
JUNK_NAMES = {".DS_Store", "Thumbs.db", "__pycache__", ".git", ".ipynb_checkpoints"}
JUNK_SUFFIXES = (".pyc", ".pyo", ".swp")

LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
SCHEME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Issue:
    code: str
    severity: Severity
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity.value,
            "message": self.message,
            "line": self.line,
        }

    def __str__(self) -> str:
        where = f"satır {self.line}: " if self.line else ""
        return f"{self.code} [{self.severity.value}] {where}{self.message}"


@dataclass
class ValidationResult:
    path: Path
    issues: list[Issue] = field(default_factory=list)
    document: SkillDocument | None = None

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.WARNING]

    @property
    def ok(self) -> bool:
        return not self.errors

    def passed(self, strict: bool = False) -> bool:
        return self.ok and not (strict and self.warnings)

    def codes(self) -> list[str]:
        return [i.code for i in self.issues]

    def to_dict(self) -> dict[str, Any]:
        meta = self.document.meta if self.document else {}
        return {
            "path": str(self.path),
            "name": meta.get("name"),
            "ok": self.ok,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [i.to_dict() for i in self.issues],
        }


def resolve_skill_dir(path: str | Path) -> Path:
    """Klasör ya da doğrudan SKILL.md yolu verilebilir; skill klasörünü döndürür."""
    path = Path(path)
    if path.is_file() and path.name == SKILL_FILE:
        return path.parent
    return path


def validate_skill(path: str | Path) -> ValidationResult:
    skill_dir = resolve_skill_dir(path)
    result = ValidationResult(path=skill_dir)
    add = result.issues.append

    if not skill_dir.is_dir():
        add(Issue("E000", Severity.ERROR, f"Klasör bulunamadı: {skill_dir}"))
        return result
    skill_file = skill_dir / SKILL_FILE
    if not skill_file.is_file():
        add(Issue("E001", Severity.ERROR, f"{SKILL_FILE} dosyası yok"))
        return result

    try:
        text = skill_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        add(Issue("E002", Severity.ERROR, f"{SKILL_FILE} UTF-8 olarak okunamadı"))
        return result
    try:
        document = parse(text)
    except FrontmatterError as exc:
        add(Issue("E002", Severity.ERROR, str(exc), line=exc.line))
        return result
    result.document = document

    _check_meta(document, skill_dir, add)
    _check_body(document, add)
    _check_links(document, skill_dir, add)
    _check_files(skill_dir, add)
    return result


def _check_meta(document: SkillDocument, skill_dir: Path, add) -> None:
    meta = document.meta

    name = meta.get("name")
    if name is None or (isinstance(name, str) and not name.strip()):
        add(Issue("E003", Severity.ERROR, "Ön bilgide 'name' alanı zorunlu"))
    elif not isinstance(name, str):
        add(Issue("E004", Severity.ERROR, "'name' bir metin olmalı"))
    else:
        for problem in name_problems(name):
            add(Issue("E004", Severity.ERROR, f"Geçersiz ad '{name}': {problem}"))
        if skill_dir.name != name and not name_problems(name):
            add(
                Issue(
                    "E005",
                    Severity.ERROR,
                    f"Ad '{name}' klasör adıyla ('{skill_dir.name}') aynı olmalı",
                )
            )

    description = meta.get("description")
    if description is None or (isinstance(description, str) and not description.strip()):
        add(Issue("E006", Severity.ERROR, "Ön bilgide 'description' alanı zorunlu"))
    elif not isinstance(description, str):
        add(Issue("E006", Severity.ERROR, "'description' bir metin olmalı"))
    else:
        text = description.strip()
        if len(text) > MAX_DESCRIPTION_LENGTH:
            add(
                Issue(
                    "E007",
                    Severity.ERROR,
                    f"Açıklama en fazla {MAX_DESCRIPTION_LENGTH} karakter olabilir ({len(text)} karakter)",
                )
            )
        if "<" in text or ">" in text:
            add(Issue("E008", Severity.ERROR, "Açıklama '<' ya da '>' karakteri içeremez"))
        if len(text) < MIN_DESCRIPTION_LENGTH:
            add(
                Issue(
                    "W103",
                    Severity.WARNING,
                    "Açıklama çok kısa; skill'in ne yaptığını ve ne zaman kullanılacağını yazın",
                )
            )
        if PLACEHOLDER in text:
            add(Issue("W108", Severity.WARNING, "Açıklamada doldurulmamış TODO var"))

    for key in meta:
        if key not in ALLOWED_KEYS:
            add(
                Issue(
                    "W101",
                    Severity.WARNING,
                    f"Bilinmeyen ön bilgi alanı '{key}' (izinli: {', '.join(ALLOWED_KEYS)})",
                )
            )

    tools = meta.get("allowed-tools")
    if tools is not None and not _is_tool_list(tools):
        add(Issue("E009", Severity.ERROR, "'allowed-tools' bir metin ya da metin listesi olmalı"))

    metadata = meta.get("metadata")
    if metadata is not None and not isinstance(metadata, dict):
        add(Issue("E010", Severity.ERROR, "'metadata' bir sözlük olmalı"))


def _is_tool_list(value: Any) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _check_body(document: SkillDocument, add) -> None:
    body = document.body
    if not body.strip():
        add(Issue("E011", Severity.ERROR, "SKILL.md gövdesi boş; talimatları ön bilginin altına yazın"))
        return
    lines = body.rstrip("\n").split("\n")
    if len(lines) > MAX_BODY_LINES:
        add(
            Issue(
                "W102",
                Severity.WARNING,
                f"Gövde {len(lines)} satır; {MAX_BODY_LINES} satırın altında tutup ayrıntıyı ayrı dosyalara taşıyın",
            )
        )
    for offset, line in enumerate(lines):
        if PLACEHOLDER in line:
            add(
                Issue(
                    "W108",
                    Severity.WARNING,
                    "Gövdede doldurulmamış TODO var",
                    line=document.body_line + offset,
                )
            )
            break


def iter_links(document: SkillDocument):
    """Gövdedeki markdown bağlantılarını (hedef, satır) olarak verir."""
    in_code = False
    for offset, line in enumerate(document.body.split("\n")):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        for match in LINK_PATTERN.finditer(line):
            yield match.group(1), document.body_line + offset


def _check_links(document: SkillDocument, skill_dir: Path, add) -> None:
    root = skill_dir.resolve()
    for target, line in iter_links(document):
        if target.startswith("#") or _is_url(target):
            continue
        path_part = target.split("#", 1)[0].split("?", 1)[0]
        if not path_part:
            continue
        if "\\" in path_part:
            add(Issue("W105", Severity.WARNING, f"Bağlantıda ters bölü var, '/' kullanın: {target}", line=line))
            continue
        if path_part.startswith("/") or SCHEME_PATTERN.match(path_part):
            add(Issue("W105", Severity.WARNING, f"Mutlak yol yerine skill'e göre göreli yol kullanın: {target}", line=line))
            continue
        resolved = (skill_dir / path_part).resolve()
        if root not in resolved.parents and resolved != root:
            add(Issue("E012", Severity.ERROR, f"Bağlantı skill klasörünün dışına çıkıyor: {target}", line=line))
        elif not resolved.exists():
            add(Issue("E012", Severity.ERROR, f"Bağlantı verilen dosya bulunamadı: {target}", line=line))


def _is_url(target: str) -> bool:
    """http:, mailto: gibi şemaları URL sayar; 'C:' gibi sürücü harflerini saymaz."""
    match = SCHEME_PATTERN.match(target)
    return bool(match) and len(match.group(0)) > 2


def _check_files(skill_dir: Path, add) -> None:
    for current, dirs, files in os.walk(skill_dir):
        rel_dir = Path(current).relative_to(skill_dir)
        for name in sorted(dirs):
            if name in JUNK_NAMES:
                add(Issue("W107", Severity.WARNING, f"Gereksiz klasör (pakete alınmaz): {(rel_dir / name).as_posix()}"))
        dirs[:] = sorted(d for d in dirs if d not in JUNK_NAMES)
        for name in sorted(files):
            rel = (rel_dir / name).as_posix()
            if name in JUNK_NAMES or name.endswith(JUNK_SUFFIXES):
                add(Issue("W107", Severity.WARNING, f"Gereksiz dosya (pakete alınmaz): {rel}"))
                continue
            size = (Path(current) / name).stat().st_size
            if size > MAX_FILE_BYTES:
                add(
                    Issue(
                        "W106",
                        Severity.WARNING,
                        f"Büyük dosya ({size // 1024} KB): {rel}; skill'leri küçük tutun",
                    )
                )
