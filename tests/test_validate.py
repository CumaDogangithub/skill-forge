import os

import pytest

from conftest import GOOD_DESCRIPTION, write_skill
from skill_forge.validate import MAX_BODY_LINES, Severity, validate_skill


def codes(path):
    return validate_skill(path).codes()


def test_good_skill_passes(good_skill):
    result = validate_skill(good_skill)
    assert result.ok
    assert result.passed(strict=True)
    assert result.issues == []
    assert result.document.name == "satis-raporu"


def test_accepts_skill_md_path(good_skill):
    assert validate_skill(good_skill / "SKILL.md").path == good_skill


def test_missing_directory(tmp_path):
    assert codes(tmp_path / "yok") == ["E000"]


def test_missing_skill_file(tmp_path):
    (tmp_path / "bos").mkdir()
    assert codes(tmp_path / "bos") == ["E001"]


def test_broken_frontmatter(tmp_path):
    skill = tmp_path / "bozuk"
    skill.mkdir()
    (skill / "SKILL.md").write_text("# Ön bilgi yok\n", encoding="utf-8")
    result = validate_skill(skill)
    assert result.codes() == ["E002"]
    assert result.issues[0].line == 1


def test_missing_name_and_description(tmp_path):
    skill = write_skill(tmp_path, meta="license: MIT\n")
    assert set(codes(skill)) == {"E003", "E006"}


@pytest.mark.parametrize("name", ["Satis", "satis_raporu", "claude-rapor"])
def test_invalid_name(tmp_path, name):
    skill = write_skill(tmp_path, name="klasor", meta=f"name: {name}\ndescription: {GOOD_DESCRIPTION}\n")
    assert "E004" in codes(skill)
    assert "E005" not in codes(skill)


def test_name_must_match_directory(tmp_path):
    skill = write_skill(tmp_path, name="klasor", meta=f"name: baska-ad\ndescription: {GOOD_DESCRIPTION}\n")
    assert codes(skill) == ["E005"]


def test_name_must_be_text(tmp_path):
    skill = write_skill(tmp_path, name="klasor", meta=f"name: 42\ndescription: {GOOD_DESCRIPTION}\n")
    assert codes(skill) == ["E004"]


def test_description_too_long(tmp_path):
    skill = write_skill(tmp_path, meta=f"name: satis-raporu\ndescription: {'a' * 1100}\n")
    assert codes(skill) == ["E007"]


def test_description_angle_brackets(tmp_path):
    skill = write_skill(tmp_path, meta=f"name: satis-raporu\ndescription: '{GOOD_DESCRIPTION} <b>'\n")
    assert codes(skill) == ["E008"]


def test_short_description_is_warning(tmp_path):
    skill = write_skill(tmp_path, meta="name: satis-raporu\ndescription: Rapor yazar\n")
    result = validate_skill(skill)
    assert result.codes() == ["W103"]
    assert result.ok and not result.passed(strict=True)


def test_unknown_key_warning(tmp_path):
    meta = f"name: satis-raporu\ndescription: {GOOD_DESCRIPTION}\nversion: 1\nlicense: MIT\n"
    result = validate_skill(write_skill(tmp_path, meta=meta))
    assert result.codes() == ["W101"]
    assert result.issues[0].severity is Severity.WARNING
    assert "version" in result.issues[0].message


@pytest.mark.parametrize(
    "value, ok",
    [("Read, Bash", True), ("[Read, Bash]", True), ("[Read, 3]", False), ("{a: b}", False)],
)
def test_allowed_tools_type(tmp_path, value, ok):
    meta = f"name: satis-raporu\ndescription: {GOOD_DESCRIPTION}\nallowed-tools: {value}\n"
    assert ("E009" not in codes(write_skill(tmp_path, meta=meta))) is ok


def test_metadata_must_be_mapping(tmp_path):
    meta = f"name: satis-raporu\ndescription: {GOOD_DESCRIPTION}\nmetadata: [1, 2]\n"
    assert codes(write_skill(tmp_path, meta=meta)) == ["E010"]


def test_empty_body(tmp_path):
    assert codes(write_skill(tmp_path, body="\n\n")) == ["E011"]


def test_long_body_warning(tmp_path):
    body = "\n".join(f"Satır {i}" for i in range(MAX_BODY_LINES + 5)) + "\n"
    assert codes(write_skill(tmp_path, body=body)) == ["W102"]


def test_todo_placeholders(tmp_path):
    meta = "name: satis-raporu\ndescription: 'TODO: bu skill ne yapıyor, ne zaman kullanılır yazılacak'\n"
    result = validate_skill(write_skill(tmp_path, meta=meta, body="# Başlık\n\nTODO: adımlar\nTODO: ikinci\n"))
    assert result.codes() == ["W108", "W108"]
    assert result.issues[1].line == 8


def test_existing_relative_links_pass(tmp_path):
    body = "Bkz. [kurallar](references/kurallar.md#vergi) ve ![logo](assets/logo.png).\n[site](https://example.com) [bölüm](#adimlar)\n"
    files = {"references/kurallar.md": "# Kurallar\n", "assets/logo.png": "png"}
    assert codes(write_skill(tmp_path, body=body, files=files)) == []


def test_broken_link_reports_line(tmp_path):
    body = "# Başlık\n\nBkz. [kurallar](references/yok.md)\n"
    result = validate_skill(write_skill(tmp_path, body=body))
    assert result.codes() == ["E012"]
    assert result.issues[0].line == 8


def test_link_outside_skill(tmp_path):
    (tmp_path / "disari.md").write_text("x", encoding="utf-8")
    result = validate_skill(write_skill(tmp_path, body="[dışarı](../disari.md)\n"))
    assert result.codes() == ["E012"]
    assert "dışına" in result.issues[0].message


def test_absolute_and_backslash_links_warn(tmp_path):
    body = "[a](/etc/passwd) [b](scripts\\run.py) [c](C:/dosya.md)\n"
    assert codes(write_skill(tmp_path, body=body)) == ["W105", "W105", "W105"]


def test_links_in_code_blocks_are_ignored(tmp_path):
    body = "```markdown\n[örnek](yok.md)\n```\n"
    assert codes(write_skill(tmp_path, body=body)) == []


def test_junk_files_warning(tmp_path):
    skill = write_skill(tmp_path, files={".DS_Store": "x", "scripts/__pycache__/a.pyc": "x"})
    result = validate_skill(skill)
    assert result.codes() == ["W107", "W107"]
    assert result.ok


def test_large_file_warning(tmp_path, monkeypatch):
    monkeypatch.setattr("skill_forge.validate.MAX_FILE_BYTES", 1000)
    skill = write_skill(tmp_path, files={"assets/veri.csv": "a,b\n" * 500})
    assert codes(skill) == ["W106"]


def test_to_dict(good_skill):
    data = validate_skill(good_skill).to_dict()
    assert data["name"] == "satis-raporu"
    assert data["ok"] is True
    assert data["issues"] == []
    assert data["path"] == os.fspath(good_skill)
