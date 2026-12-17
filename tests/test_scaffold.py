import os

import pytest

from skill_forge.frontmatter import parse
from skill_forge.scaffold import ScaffoldError, create_skill, resolve_name
from skill_forge.templates import DEFAULT_DESCRIPTION, TEMPLATES, get_template
from skill_forge.validate import validate_skill


def test_resolve_name_keeps_valid_name():
    assert resolve_name("pdf-ozetleyici") == ("pdf-ozetleyici", "Pdf Ozetleyici")


def test_resolve_name_slugifies_title():
    assert resolve_name("PDF Özetleyici") == ("pdf-ozetleyici", "PDF Özetleyici")


@pytest.mark.parametrize("raw", ["!!!", "Claude Yardımcı"])
def test_resolve_name_rejects(raw):
    with pytest.raises(ScaffoldError):
        resolve_name(raw)


@pytest.mark.parametrize("template", sorted(TEMPLATES))
def test_every_template_produces_valid_skill(tmp_path, template):
    result = create_skill("Sözleşme Okuyucu", tmp_path, template=template)
    assert result.path == tmp_path / "sozlesme-okuyucu"
    check = validate_skill(result.path)
    assert check.ok, [str(i) for i in check.issues]
    # Doldurulmamış TODO'lar yalnızca uyarı olarak görünür.
    assert set(check.codes()) == {"W108"}
    for rel in result.files:
        assert (result.path / rel).exists()


def test_description_is_written_to_frontmatter(tmp_path):
    text = "Sözleşmeleri madde madde özetler: riskli maddeleri işaretler. Sözleşme incelemesinde kullan."
    result = create_skill("sozlesme-okuyucu", tmp_path, description=text)
    doc = parse((result.path / "SKILL.md").read_text(encoding="utf-8"))
    assert doc.meta == {"name": "sozlesme-okuyucu", "description": text}
    assert "# Sozlesme Okuyucu" in doc.body


def test_default_description_is_placeholder(tmp_path):
    result = create_skill("ornek", tmp_path)
    doc = parse((result.path / "SKILL.md").read_text(encoding="utf-8"))
    assert doc.description == DEFAULT_DESCRIPTION


@pytest.mark.skipif(os.name == "nt", reason="çalıştırma izni Windows'ta yok")
def test_script_is_executable(tmp_path):
    result = create_skill("ornek", tmp_path, template="scripts")
    assert os.access(result.path / "scripts" / "ornek.py", os.X_OK)


def test_refuses_non_empty_directory(tmp_path):
    create_skill("ornek", tmp_path)
    with pytest.raises(ScaffoldError, match="--force"):
        create_skill("ornek", tmp_path)
    assert create_skill("ornek", tmp_path, force=True).name == "ornek"


def test_unknown_template(tmp_path):
    with pytest.raises(ScaffoldError, match="Bilinmeyen şablon"):
        create_skill("ornek", tmp_path, template="yok")


def test_get_template_lists_choices():
    with pytest.raises(KeyError, match="basic"):
        get_template("yok")
