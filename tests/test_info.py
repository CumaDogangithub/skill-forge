import pytest

from conftest import GOOD_DESCRIPTION, write_skill
from skill_forge.info import estimate_tokens, skill_info
from skill_forge.package import build_package


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abc") == 1
    assert estimate_tokens("a" * 400) == 100


def test_info_for_directory(tmp_path):
    skill = write_skill(tmp_path, files={"references/a.md": "# A\n"})
    info = skill_info(skill)
    assert info.name == "satis-raporu"
    assert info.description == GOOD_DESCRIPTION
    assert info.files == ["SKILL.md", "references/a.md"]
    assert info.body_lines == 6
    assert info.body_tokens > 0
    assert info.description_tokens == estimate_tokens(GOOD_DESCRIPTION)


def test_info_for_package_matches_directory(tmp_path):
    skill = write_skill(tmp_path, files={"references/a.md": "# A\n"})
    package = build_package(skill)
    from_dir = skill_info(skill).to_dict()
    from_pkg = skill_info(package.path).to_dict()
    for key in ("name", "files", "total_bytes", "body_lines", "body_tokens"):
        assert from_dir[key] == from_pkg[key]
    assert from_pkg["file_count"] == 2


def test_info_without_frontmatter_uses_folder_name(tmp_path):
    skill = tmp_path / "duz-metin"
    skill.mkdir()
    (skill / "SKILL.md").write_text("Sadece metin\n", encoding="utf-8")
    info = skill_info(skill)
    assert info.name == "duz-metin"
    assert info.description is None


def test_info_missing_skill(tmp_path):
    with pytest.raises(FileNotFoundError):
        skill_info(tmp_path)
