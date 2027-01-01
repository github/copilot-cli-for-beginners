import runpy
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

import books


@pytest.fixture
def collection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> books.BookCollection:
    monkeypatch.setattr(books, "DATA_FILE", tmp_path / "data.json")
    return books.BookCollection()


def run_command(monkeypatch: pytest.MonkeyPatch, command: str, title: str = "") -> None:
    monkeypatch.setattr(sys, "argv", ["book_app.py", command])
    monkeypatch.setattr("builtins.input", lambda prompt: title)
    runpy.run_module("book_app", run_name="__main__")


def test_read_updates_only_first_match(
    collection: books.BookCollection, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    collection.add_book("Dune", "Frank Herbert", 1965)
    collection.add_book("Dune", "Frank Herbert", 2005)
    run_command(monkeypatch, "read", "  dUnE  ")

    assert "marked as read successfully" in capsys.readouterr().out
    assert [book.read for book in books.BookCollection().list_books()] == [True, False]


@pytest.mark.parametrize(
    "title, message",
    [
        ("   ", "Please enter a book title"),
        ("Dun", "Book not found"),
        ("Dune", "already marked as read"),
    ],
)
def test_read_skips_save(
    collection: books.BookCollection,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
    title: str,
    message: str,
) -> None:
    collection.add_book("Dune", "Frank Herbert", 1965)
    collection.mark_as_read("Dune")
    save = Mock()
    monkeypatch.setattr(books.BookCollection, "save_books", save)
    run_command(monkeypatch, "read", title)

    assert message in capsys.readouterr().out
    save.assert_not_called()


def test_read_reports_save_failure(
    collection: books.BookCollection, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    collection.add_book("Dune", "Frank Herbert", 1965)
    monkeypatch.setattr(books.BookCollection, "save_books", Mock(side_effect=PermissionError("denied")))
    run_command(monkeypatch, "read", "Dune")

    output = capsys.readouterr().out
    assert "Could not save" in output
    assert "successfully" not in output


def test_help_lists_read(
    collection: books.BookCollection, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    run_command(monkeypatch, "help")
    assert "Mark a book as read" in capsys.readouterr().out
