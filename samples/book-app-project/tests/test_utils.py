from unittest.mock import patch

import pytest

from utils import get_book_details


@pytest.mark.parametrize(
    "title, author, year, expected",
    [
        ("Dune", "Frank Herbert", "1965", ("Dune", "Frank Herbert", 1965)),
        (
            "  The Hobbit\t",
            " J.R.R. Tolkien ",
            " 1937 ",
            ("The Hobbit", "J.R.R. Tolkien", 1937),
        ),
        ("", "Jane Austen", "1813", ("", "Jane Austen", 1813)),
        ("Emma", "", "1815", ("Emma", "", 1815)),
        ("   ", "\t", "2000", ("", "", 2000)),
    ],
)
def test_get_book_details_trims_fields_and_converts_year(
    title: str,
    author: str,
    year: str,
    expected: tuple[str, str, int],
    capsys: pytest.CaptureFixture[str],
) -> None:
    with patch("builtins.input", side_effect=[title, author, year]):
        assert get_book_details() == expected
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("year", ["", "   ", "unknown", "19O0", "2020.5", "2020-01-01"])
def test_get_book_details_warns_and_defaults_invalid_year(
    year: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with patch("builtins.input", side_effect=["Dune", "Frank Herbert", year]):
        assert get_book_details() == ("Dune", "Frank Herbert", 0)
    assert capsys.readouterr().out.strip() == "Invalid year. Defaulting to 0."


def test_get_book_details_preserves_long_title() -> None:
    title = "A" * 10_000 + " The End"
    with patch("builtins.input", side_effect=[title, "Jane Doe", "2020"]):
        assert get_book_details() == (title, "Jane Doe", 2020)


@pytest.mark.parametrize(
    "author",
    ["Flannery O'Connor", "Jean-Paul Sartre", "Gabriel García Márquez", "李白"],
)
def test_get_book_details_preserves_author_characters(author: str) -> None:
    with patch("builtins.input", side_effect=["Selected Works", author, "2020"]):
        assert get_book_details() == ("Selected Works", author, 2020)
