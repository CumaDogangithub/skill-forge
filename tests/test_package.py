import hashlib
import os
import zipfile

import pytest

from conftest import write_skill
from skill_forge.package import (
    PackageError,
    build_package,
    collect_files,
    is_excluded,
    read_package,
    verify_package,
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "rel, excluded",
    [
        ("SKILL.md", False),
        ("scripts/run.py", False),
        ("scripts/__pycache__/run.cpython-312.pyc", True),
        (".DS_Store", True),
        ("eski.skill", True),
        (".git/config", True),
        ("assets/.gitkeep", False),
    ],
)
def test_is_excluded(rel, excluded):
    assert is_excluded(rel) is excluded


def test_collect_files_is_sorted_and_filtered(tmp_path):
    skill = write_skill(
        tmp_path,
        files={"scripts/b.py": "", "references/a.md": "", "scripts/__pycache__/b.pyc": "", ".DS_Store": ""},
    )
    assert collect_files(skill) == ["SKILL.md", "references/a.md", "scripts/b.py"]


def test_build_package_layout(good_skill, tmp_path):
    result = build_package(good_skill, output=tmp_path / "out" / "paket.skill")
    assert result.path == tmp_path / "out" / "paket.skill"
    with zipfile.ZipFile(result.path) as archive:
        assert archive.namelist() == ["satis-raporu/SKILL.md"]
        assert archive.read("satis-raporu/SKILL.md") == (good_skill / "SKILL.md").read_bytes()
    assert result.size == result.path.stat().st_size


def test_default_output_next_to_skill(good_skill):
    result = build_package(good_skill)
    assert result.path == good_skill.parent / "satis-raporu.skill"


def test_output_directory(good_skill, tmp_path):
    result = build_package(good_skill, output=f"{tmp_path / 'dist'}{os.sep}")
    assert result.path == tmp_path / "dist" / "satis-raporu.skill"


def test_package_is_deterministic(tmp_path):
    skill = write_skill(tmp_path, files={"references/a.md": "# A\n"})
    first = build_package(skill, output=tmp_path / "1.skill")
    os.utime(skill / "SKILL.md", (1_000_000, 1_000_000))
    second = build_package(skill, output=tmp_path / "2.skill")
    assert sha(first.path) == sha(second.path)


@pytest.mark.skipif(os.name == "nt", reason="çalıştırma izni Windows'ta yok")
def test_executable_bit_is_kept(tmp_path):
    skill = write_skill(tmp_path, files={"scripts/run.py": "print(1)\n"})
    (skill / "scripts" / "run.py").chmod(0o755)
    result = build_package(skill)
    with zipfile.ZipFile(result.path) as archive:
        mode = archive.getinfo("satis-raporu/scripts/run.py").external_attr >> 16
    assert mode & 0o111


def test_refuses_invalid_skill(tmp_path):
    skill = write_skill(tmp_path, body="")
    with pytest.raises(PackageError) as info:
        build_package(skill)
    assert info.value.validation.codes() == ["E011"]
    assert not (tmp_path / "satis-raporu.skill").exists()


def test_strict_refuses_warnings(tmp_path):
    skill = write_skill(tmp_path, meta="name: satis-raporu\ndescription: Kısa\n")
    with pytest.raises(PackageError, match="uyarı"):
        build_package(skill, strict=True)
    assert build_package(skill).path.exists()


def test_refuses_overwrite_without_force(good_skill):
    build_package(good_skill)
    with pytest.raises(PackageError, match="--force"):
        build_package(good_skill)
    assert build_package(good_skill, force=True).path.exists()


def test_read_and_verify_package(tmp_path):
    skill = write_skill(tmp_path, files={"references/a.md": "# A\n"})
    result = build_package(skill)
    contents = read_package(result.path)
    assert sorted(contents) == ["SKILL.md", "references/a.md"]
    check = verify_package(result.path)
    assert check.ok
    assert check.path == result.path


def test_read_package_rejects_non_zip(tmp_path):
    fake = tmp_path / "sahte.skill"
    fake.write_text("zip değil", encoding="utf-8")
    with pytest.raises(PackageError, match="geçerli"):
        read_package(fake)


@pytest.mark.parametrize(
    "entries, message",
    [
        ({"a/SKILL.md": "x", "b/SKILL.md": "x"}, "tek bir skill"),
        ({"a/README.md": "x"}, "SKILL.md"),
        ({"a/../kotu.md": "x", "a/SKILL.md": "x"}, "güvensiz"),
    ],
)
def test_read_package_rejects_bad_layout(tmp_path, entries, message):
    path = tmp_path / "kotu.skill"
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    with pytest.raises(PackageError, match=message):
        read_package(path)
