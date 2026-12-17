"""skill-forge komut satırı arayüzü."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .info import skill_info
from .package import PACKAGE_SUFFIX, PackageError, build_package, verify_package
from .scaffold import ScaffoldError, create_skill
from .templates import TEMPLATES
from .validate import SKILL_FILE, ValidationResult, validate_skill


def expand_paths(paths: list[str]) -> list[Path]:
    """SKILL.md içermeyen bir klasör verilirse alt klasörlerdeki skill'leri bulur."""
    expanded: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir() and not (path / SKILL_FILE).exists():
            children = sorted(p.parent for p in path.glob(f"*/{SKILL_FILE}"))
            expanded.extend(children or [path])
        else:
            expanded.append(path)
    return expanded


def _validate_one(path: Path) -> ValidationResult:
    if path.is_file() and path.suffix == PACKAGE_SUFFIX:
        return verify_package(path)
    return validate_skill(path)


def _print_result(result: ValidationResult, strict: bool) -> None:
    status = "GEÇTİ" if result.passed(strict) else "KALDI"
    name = result.document.meta.get("name") if result.document else None
    label = f"{name} ({result.path})" if name else str(result.path)
    print(f"{status} {label}: {len(result.errors)} hata, {len(result.warnings)} uyarı")
    for issue in result.issues:
        print(f"  {issue}")


def cmd_new(args: argparse.Namespace) -> int:
    result = create_skill(
        args.name,
        parent=args.dir,
        template=args.template,
        description=args.description,
        force=args.force,
    )
    print(f"'{result.name}' skill'i oluşturuldu: {result.path}")
    for rel in result.files:
        print(f"  + {rel}")
    print("Sıradaki adım: SKILL.md içindeki TODO'ları doldurup 'skill-forge validate' çalıştırın.")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    results = [_validate_one(path) for path in expand_paths(args.paths)]
    if args.format == "json":
        payload = [r.to_dict() | {"passed": r.passed(args.strict)} for r in results]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for result in results:
            _print_result(result, args.strict)
    failed = sum(not r.passed(args.strict) for r in results)
    if len(results) > 1 and args.format == "text":
        print(f"\n{len(results)} skill denetlendi, {failed} tanesi kaldı.")
    return 1 if failed else 0


def cmd_package(args: argparse.Namespace) -> int:
    try:
        result = build_package(args.path, output=args.output, force=args.force, strict=args.strict)
    except PackageError as exc:
        if exc.validation is not None and not exc.validation.passed(args.strict):
            _print_result(exc.validation, args.strict)
        raise
    warnings = len(result.validation.warnings) if result.validation else 0
    print(f"Paket hazır: {result.path} ({len(result.files)} dosya, {result.size} bayt)")
    if warnings:
        print(f"Not: {warnings} uyarı var; 'skill-forge validate {args.path}' ile görebilirsiniz.")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    info = skill_info(args.path)
    if args.format == "json":
        print(json.dumps(info.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"Ad:        {info.name}")
    print(f"Açıklama:  {info.description}")
    print(f"Dosyalar:  {len(info.files)} ({info.total_bytes} bayt)")
    for rel in info.files:
        print(f"  - {rel}")
    print(f"Gövde:     {info.body_lines} satır, ~{info.body_tokens} token")
    print(f"Açıklama:  ~{info.description_tokens} token (her konuşmada yüklenir)")
    return 0


def cmd_templates(args: argparse.Namespace) -> int:
    width = max(len(name) for name in TEMPLATES)
    for name, template in TEMPLATES.items():
        print(f"{name.ljust(width)}  {template.summary}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill-forge",
        description="Claude skill'leri için iskelet oluşturma, doğrulama ve paketleme aracı",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="şablondan yeni skill oluştur")
    new.add_argument("name", help="skill adı ya da başlığı (ör. 'PDF Özetleyici')")
    new.add_argument("-d", "--dir", default=".", help="skill'in oluşturulacağı üst klasör")
    new.add_argument("-t", "--template", default="basic", choices=sorted(TEMPLATES), help="şablon")
    new.add_argument("--description", help="ön bilgiye yazılacak açıklama")
    new.add_argument("--force", action="store_true", help="dolu klasörün üzerine yaz")
    new.set_defaults(func=cmd_new)

    validate = sub.add_parser("validate", help="SKILL.md ve klasörü denetle")
    validate.add_argument("paths", nargs="+", help="skill klasörü, SKILL.md, .skill dosyası ya da skill'lerin üst klasörü")
    validate.add_argument("--strict", action="store_true", help="uyarıları da başarısızlık say")
    validate.add_argument("--format", choices=("text", "json"), default="text", help="çıktı biçimi")
    validate.set_defaults(func=cmd_validate)

    package = sub.add_parser("package", help="skill'i .skill arşivine paketle")
    package.add_argument("path", help="skill klasörü")
    package.add_argument("-o", "--output", help="çıktı dosyası ya da klasörü")
    package.add_argument("--force", action="store_true", help="var olan paketin üzerine yaz")
    package.add_argument("--strict", action="store_true", help="uyarı varsa paketleme")
    package.set_defaults(func=cmd_package)

    info = sub.add_parser("info", help="skill ya da paket özetini göster")
    info.add_argument("path", help="skill klasörü ya da .skill dosyası")
    info.add_argument("--format", choices=("text", "json"), default="text", help="çıktı biçimi")
    info.set_defaults(func=cmd_info)

    templates = sub.add_parser("templates", help="şablonları listele")
    templates.set_defaults(func=cmd_templates)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ScaffoldError, PackageError, FileNotFoundError) as exc:
        print(f"hata: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
