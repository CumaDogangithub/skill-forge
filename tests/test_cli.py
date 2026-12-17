import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import write_skill
import skill_forge
from skill_forge import __version__
from skill_forge.cli import expand_paths, main


def run(capsys, *args):
    code = main(list(map(str, args)))
    out, err = capsys.readouterr()
    return code, out, err


def test_new_validate_package_flow(tmp_path, capsys):
    code, out, _ = run(
        capsys,
        "new",
        "Kod İnceleme",
        "--dir",
        tmp_path,
        "--template",
        "full",
        "--description",
        "Python kodunu okunabilirlik ve hata riskine göre inceler. Kod incelemesi istendiğinde kullan.",
    )
    assert code == 0
    assert "kod-inceleme" in out
    skill = tmp_path / "kod-inceleme"

    code, out, _ = run(capsys, "validate", skill)
    assert code == 0
    assert out.startswith("GEÇTİ kod-inceleme")
    assert "W108" in out

    code, out, _ = run(capsys, "validate", skill, "--strict")
    assert code == 1
    assert out.startswith("KALDI")

    code, out, _ = run(capsys, "package", skill, "-o", tmp_path / "dist" / "kod.skill")
    assert code == 0
    assert "Paket hazır" in out
    assert "1 uyarı" in out
    assert (tmp_path / "dist" / "kod.skill").exists()

    code, out, _ = run(capsys, "validate", tmp_path / "dist" / "kod.skill")
    assert code == 0
    assert "kod.skill" in out


def test_validate_folder_of_skills(tmp_path, capsys):
    write_skill(tmp_path, name="bir")
    write_skill(tmp_path, name="iki", body="")
    code, out, _ = run(capsys, "validate", tmp_path)
    assert code == 1
    assert "GEÇTİ bir" in out
    assert "KALDI iki" in out
    assert "2 skill denetlendi, 1 tanesi kaldı." in out


def test_expand_paths(tmp_path):
    write_skill(tmp_path, name="b")
    write_skill(tmp_path, name="a")
    assert expand_paths([str(tmp_path)]) == [tmp_path / "a", tmp_path / "b"]
    assert expand_paths([str(tmp_path / "a")]) == [tmp_path / "a"]
    assert expand_paths([str(tmp_path / "yok")]) == [tmp_path / "yok"]


def test_package_failure_prints_issues(tmp_path, capsys):
    skill = write_skill(tmp_path, body="")
    code, out, err = run(capsys, "package", skill)
    assert code == 1
    assert "E011" in out
    assert err.startswith("hata: Doğrulama başarısız")


def test_new_rejects_reserved_name(tmp_path, capsys):
    code, _, err = run(capsys, "new", "claude-araci", "--dir", tmp_path)
    assert code == 1
    assert "ayrılmış" in err


def test_info_text(good_skill, capsys):
    code, out, _ = run(capsys, "info", good_skill)
    assert code == 0
    assert "Ad:        satis-raporu" in out
    assert "- SKILL.md" in out


def test_templates_lists_all(capsys):
    code, out, _ = run(capsys, "templates")
    assert code == 0
    for name in ("basic", "scripts", "references", "full"):
        assert name in out


def test_version_and_usage_errors(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert __version__ in capsys.readouterr().out
    with pytest.raises(SystemExit) as info:
        main([])
    assert info.value.code == 2


def test_validate_json(tmp_path, capsys):
    write_skill(tmp_path, name="bir")
    write_skill(tmp_path, name="iki", meta="name: iki\ndescription: Kısa\n")
    code, out, _ = run(capsys, "validate", tmp_path, "--format", "json", "--strict")
    assert code == 1
    data = json.loads(out)
    assert [d["name"] for d in data] == ["bir", "iki"]
    assert [d["passed"] for d in data] == [True, False]
    assert data[1]["issues"][0]["code"] == "W103"


def test_info_json(good_skill, capsys):
    code, out, _ = run(capsys, "info", good_skill, "--format", "json")
    assert code == 0
    data = json.loads(out)
    assert data["name"] == "satis-raporu"
    assert data["file_count"] == 1


def test_module_entry_point(good_skill):
    src = str(Path(skill_forge.__file__).resolve().parents[1])
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [src, os.environ.get("PYTHONPATH")]))}
    proc = subprocess.run(
        [sys.executable, "-m", "skill_forge", "validate", str(good_skill)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert "GEÇTİ" in proc.stdout
