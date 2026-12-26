"""
Tests for the CLI.
"""

import json

import pytest

from spacetar.app.run import app, main


@pytest.fixture(autouse=True)
def wide(monkeypatch):
    """
    A wide terminal, so that tables don't break words.
    """

    monkeypatch.setenv("COLUMNS", "160")


def run(capsys, *args):
    """
    Run a command, and give back what it prints.
    """

    app(args, result_action="return_value")
    return capsys.readouterr().out


def test_one(capsys):
    """
    One result is shown in full.
    """

    out = run(capsys, "molecules", "ethanol")
    assert "CH₃CH₂OH" in out and "Sgr B2" in out


def test_many(capsys):
    """
    Several are shown in a table, that counts them.
    """

    out = run(capsys, "telescopes", "--diameter", "100")
    assert "2 of" in out and "Effelsberg" in out


def test_ranges(capsys):
    """
    Ranges are two numbers after an option.
    """

    found = json.loads(run(capsys, "molecules", "--year", "1970", "1971", "--json"))
    assert found and {m["year"] for m in found} == {1970, 1971}


@pytest.mark.parametrize(
    "command", ["molecules", "sources", "telescopes", "references"]
)
def test_json(capsys, command):
    """
    Every command can print JSON.
    """

    assert json.loads(run(capsys, command, "--json"))


def test_bibtex(capsys):
    """
    Papers can be printed as BibTeX.
    """

    out = run(capsys, "references", "--molecule", "ethanol", "--bibtex")
    assert out.startswith("@article{")
    # Braces around a whole name would make it an organization's.
    assert "author = {Zuckerman, B. and " in out


def test_nothing(capsys):
    """
    Finding nothing says so, and fails.
    """

    with pytest.raises(SystemExit) as err:
        run(capsys, "molecules", "unobtainium")
    assert err.value.code == 1
    assert "--like" in capsys.readouterr().out


def test_wrong(capsys):
    """
    Mistakes give a message, not a traceback.
    """

    with pytest.raises(SystemExit) as err:
        main(["molecules", "--year", "1", "2", "3"])
    assert err.value.code == 1
    assert "ABORT" in capsys.readouterr().err
