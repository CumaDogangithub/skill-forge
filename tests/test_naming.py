import pytest

from skill_forge.naming import MAX_NAME_LENGTH, is_valid_name, name_problems, slugify, title_from_name


@pytest.mark.parametrize(
    "text, expected",
    [
        ("PDF Özetleyici", "pdf-ozetleyici"),
        ("Çağrı Şablonu", "cagri-sablonu"),
        ("  İş  Planı  ", "is-plani"),
        ("rapor_yazici v2", "rapor-yazici-v2"),
        ("Crème brûlée", "creme-brulee"),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_slugify_limits_length():
    assert len(slugify("a" * 100)) == MAX_NAME_LENGTH


@pytest.mark.parametrize("name", ["ornek", "pdf-ozetleyici", "rapor2", "a-b-c"])
def test_valid_names(name):
    assert is_valid_name(name)


@pytest.mark.parametrize(
    "name", ["", "Ornek", "ornek_skill", "-ornek", "ornek-", "a--b", "ör-nek", "a" * 65]
)
def test_invalid_names(name):
    assert not is_valid_name(name)


@pytest.mark.parametrize("name", ["claude-helper", "my-anthropic-tool", "claudeish"])
def test_reserved_words(name):
    assert any("ayrılmış" in p for p in name_problems(name))


def test_title_from_name():
    assert title_from_name("pdf-ozetleyici") == "Pdf Ozetleyici"
