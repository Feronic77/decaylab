"""The same assertions run against every tested pair."""

from lab_adapter import render


def test_public_label_contract():
    assert render("  DecayLab ") == "DECAYLAB"


def test_blank_label():
    assert render("  ") == ""
