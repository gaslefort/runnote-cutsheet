"""Tests unitaires du module utils (conversion de durées)."""
import pytest

from utils import format_duration, parse_duration


@pytest.mark.parametrize(
    ("texte", "attendu_ms"),
    [
        ("00:00", 0),
        ("00:45", 45_000),
        ("12:34", 754_000),
        ("12:34.5", 754_500),
        ("12:34.05", 754_050),
        ("12:34.123", 754_123),
        ("1:02:03", 3_723_000),
        ("1:02:03.450", 3_723_450),
        (" 05:10 ", 310_000),
    ],
)
def test_parse_duration_valide(texte, attendu_ms):
    assert parse_duration(texte) == attendu_ms


@pytest.mark.parametrize(
    "texte",
    [
        "",
        "   ",
        None,
        "-1:00",
        "45",
        "abc",
        "12:",
        ":30",
        "05:60",
        "1:60:00",
        "1:02:03:04",
        "12:34.",
        "12:34.1234",
        "12:34.ab",
    ],
)
def test_parse_duration_invalide(texte):
    with pytest.raises(ValueError):
        parse_duration(texte)


def test_format_duration_et_aller_retour():
    assert format_duration(0) == "00:00"
    assert format_duration(45_000) == "00:45"
    assert format_duration(754_000) == "12:34"
    assert format_duration(754_500) == "12:34.500"
    assert format_duration(3_723_000) == "1:02:03"
    assert format_duration(3_723_050) == "1:02:03.050"

    for valeur in (0, 45_000, 754_500, 3_723_050):
        assert parse_duration(format_duration(valeur)) == valeur


def test_format_duration_negatif_refuse():
    with pytest.raises(ValueError):
        format_duration(-1)
