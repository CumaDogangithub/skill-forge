"""Yeni skill'ler için hazır şablonlar."""

from __future__ import annotations

from dataclasses import dataclass, field
from string import Template

DEFAULT_DESCRIPTION = "TODO: Bu skill'in ne yaptığını ve Claude'un onu ne zaman kullanması gerektiğini yazın."

_BODY_HEAD = """# ${title}

## Ne zaman kullanılır

TODO: Bu skill'in hangi isteklerde devreye gireceğini birkaç maddeyle yazın.

## Talimatlar

1. TODO: İlk adımı yazın.
2. Sonucu kullanıcıya kısa ve net bir özetle verin.
"""

_BODY_SCRIPTS = """
## Yardımcı betik

Tekrarlanan işlemler için [scripts/ornek.py](scripts/ornek.py) betiğini çalıştırın:

```bash
python scripts/ornek.py --girdi dosya.txt
```

Betiğin çıktısını okuyun; betiği değiştirmeden önce neden gerektiğini düşünün.
"""

_BODY_REFERENCES = """
## Ayrıntılı bilgi

Kurallar ve uç durumlar için gerektiğinde [references/REFERENCE.md](references/REFERENCE.md) dosyasını okuyun.
Bu dosyayı yalnızca ihtiyaç olduğunda açın; SKILL.md kısa kalmalı.
"""

_BODY_EXAMPLES = """
## Örnek

Kullanıcı: "TODO: örnek bir istek"

Yapılacak: TODO: beklenen davranışı yazın.
"""

_SCRIPT = '''#!/usr/bin/env python3
"""${title} skill'i için örnek yardımcı betik."""

import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="${title} yardımcı betiği")
    parser.add_argument("--girdi", required=True, help="işlenecek dosya")
    args = parser.parse_args()
    with open(args.girdi, encoding="utf-8") as handle:
        text = handle.read()
    print(f"{len(text.splitlines())} satır, {len(text.split())} kelime")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

_REFERENCE = """# ${title}: ayrıntılı başvuru

## İçindekiler

- Kurallar
- Uç durumlar

## Kurallar

TODO: Ayrıntılı kuralları buraya yazın.

## Uç durumlar

TODO: Sık karşılaşılan uç durumları ve nasıl ele alınacaklarını yazın.
"""


@dataclass(frozen=True)
class SkillTemplate:
    name: str
    summary: str
    body_parts: tuple[str, ...]
    files: dict[str, str] = field(default_factory=dict)
    executable: tuple[str, ...] = ()

    def body(self, **values: str) -> str:
        return Template("".join(self.body_parts)).substitute(values)

    def render_files(self, **values: str) -> dict[str, str]:
        return {path: Template(content).substitute(values) for path, content in self.files.items()}


TEMPLATES: dict[str, SkillTemplate] = {
    "basic": SkillTemplate(
        name="basic",
        summary="Yalnızca SKILL.md içeren en sade skill",
        body_parts=(_BODY_HEAD, _BODY_EXAMPLES),
    ),
    "scripts": SkillTemplate(
        name="scripts",
        summary="SKILL.md ve scripts/ altında çalıştırılabilir bir Python betiği",
        body_parts=(_BODY_HEAD, _BODY_SCRIPTS, _BODY_EXAMPLES),
        files={"scripts/ornek.py": _SCRIPT},
        executable=("scripts/ornek.py",),
    ),
    "references": SkillTemplate(
        name="references",
        summary="SKILL.md ve gerektiğinde okunacak references/REFERENCE.md",
        body_parts=(_BODY_HEAD, _BODY_REFERENCES, _BODY_EXAMPLES),
        files={"references/REFERENCE.md": _REFERENCE},
    ),
    "full": SkillTemplate(
        name="full",
        summary="Betik, başvuru dosyası ve assets/ klasörüyle tam iskelet",
        body_parts=(_BODY_HEAD, _BODY_SCRIPTS, _BODY_REFERENCES, _BODY_EXAMPLES),
        files={
            "scripts/ornek.py": _SCRIPT,
            "references/REFERENCE.md": _REFERENCE,
            "assets/.gitkeep": "",
        },
        executable=("scripts/ornek.py",),
    ),
}


def get_template(name: str) -> SkillTemplate:
    try:
        return TEMPLATES[name]
    except KeyError:
        known = ", ".join(sorted(TEMPLATES))
        raise KeyError(f"Bilinmeyen şablon '{name}' (seçenekler: {known})") from None
