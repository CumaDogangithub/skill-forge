"""Şablondan yeni bir skill klasörü oluşturur."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .frontmatter import render
from .naming import is_valid_name, name_problems, slugify, title_from_name
from .templates import DEFAULT_DESCRIPTION, get_template
from .validate import SKILL_FILE


class ScaffoldError(ValueError):
    """Skill oluşturulamadığında fırlatılır."""


@dataclass
class ScaffoldResult:
    path: Path
    name: str
    files: list[str] = field(default_factory=list)


def resolve_name(raw: str) -> tuple[str, str]:
    """Kullanıcının yazdığı addan (ad, başlık) çifti üretir.

    'pdf-ozetleyici' olduğu gibi kullanılır; 'PDF Özetleyici' gibi bir başlık
    sadeleştirilir ve başlık olarak saklanır.
    """
    raw = raw.strip()
    if is_valid_name(raw):
        return raw, title_from_name(raw)
    name = slugify(raw)
    problems = name_problems(name)
    if problems:
        raise ScaffoldError(f"'{raw}' geçerli bir skill adına çevrilemedi: {'; '.join(problems)}")
    return name, raw


def create_skill(
    raw_name: str,
    parent: str | Path = ".",
    template: str = "basic",
    description: str | None = None,
    force: bool = False,
) -> ScaffoldResult:
    name, title = resolve_name(raw_name)
    try:
        tpl = get_template(template)
    except KeyError as exc:
        raise ScaffoldError(str(exc.args[0])) from None

    target = Path(parent) / name
    if target.exists() and any(target.iterdir()) and not force:
        raise ScaffoldError(f"'{target}' zaten var ve boş değil (üzerine yazmak için --force)")

    description = (description or DEFAULT_DESCRIPTION).strip()
    values = {"name": name, "title": title, "description": description}
    files = {SKILL_FILE: render({"name": name, "description": description}, tpl.body(**values))}
    files.update(tpl.render_files(**values))

    result = ScaffoldResult(path=target, name=name)
    for rel, content in files.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        if rel in tpl.executable:
            path.chmod(0o755)
        result.files.append(rel)
    return result
