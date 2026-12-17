import pytest

from skill_forge.frontmatter import FrontmatterError, parse, render, split


def test_parse_reads_meta_and_body():
    doc = parse("---\nname: ornek\ndescription: Bir açıklama\n---\n\n# Başlık\nMetin\n")
    assert doc.name == "ornek"
    assert doc.description == "Bir açıklama"
    assert doc.body.strip() == "# Başlık\nMetin"
    assert doc.body_line == 5


def test_parse_handles_bom_and_crlf():
    doc = parse("﻿---\r\nname: ornek\r\n---\r\nGövde\r\n")
    assert doc.name == "ornek"
    assert doc.body == "Gövde\n"


def test_missing_opening_delimiter():
    with pytest.raises(FrontmatterError) as info:
        parse("name: ornek\n")
    assert info.value.line == 1


def test_missing_closing_delimiter():
    with pytest.raises(FrontmatterError, match="kapatan"):
        parse("---\nname: ornek\n")


def test_invalid_yaml_reports_line():
    with pytest.raises(FrontmatterError) as info:
        parse("---\nname: ornek\ndescription: [kapanmamış\n---\nGövde\n")
    assert "YAML" in str(info.value)
    assert info.value.line is not None and info.value.line >= 2


def test_non_mapping_frontmatter():
    with pytest.raises(FrontmatterError, match="sözlük"):
        parse("---\n- bir\n- iki\n---\nGövde\n")


def test_empty_frontmatter_gives_empty_meta():
    assert parse("---\n---\nGövde\n").meta == {}


def test_render_round_trip_keeps_order_and_quotes():
    meta = {"name": "ornek", "description": "İki nokta: içeren açıklama"}
    text = render(meta, "# Başlık\n")
    doc = parse(text)
    assert list(doc.meta) == ["name", "description"]
    assert doc.meta == meta
    assert text.endswith("# Başlık\n")


def test_split_returns_raw_parts():
    meta_text, body, line = split("---\na: 1\n---\nx\n")
    assert meta_text == "a: 1"
    assert body == "x\n"
    assert line == 4
