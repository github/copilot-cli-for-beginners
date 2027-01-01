# Book app review checklist

Start with the first two items: both can destroy saved books. Use temporary copies of `data.json` when testing failures.

## Critical (data loss risks, crashes)

- [ ] **Protect the last good save.** [books.py:33-36](books.py#L33-L36) empties the file before writing. Write to a temporary file in the same directory and replace the original only after the write and close succeed. Simulate a failed write and verify the original bytes remain intact.
- [ ] **Keep damaged files recoverable.** [books.py:21-31](books.py#L21-L31) treats malformed JSON as an empty collection. The next `add` overwrites the original. Start empty only when the file is missing; otherwise report the path and stop before saving.
- [ ] **Validate saved records before use.** [books.py:24-26](books.py#L24-L26) crashes on `null` or missing required fields. A numeric title can instead crash a later search, and `"false"` displays as read. Check the list, each record and its field types; report the offending record without discarding data.
- [ ] **Keep file errors from crashing commands.** [book_app.py:6](book_app.py#L6) loads the collection even for `help`. Load it only for commands that need data. Handle unreadable files, decoding failures and failed `add` or `remove` writes with clear messages instead of Python error traces.

## High (bugs, incorrect behavior)

- [ ] **Keep memory and disk consistent.** [books.py:38-67](books.py#L38-L67) changes the collection before saving. Only [the read handler](book_app.py#L68-L75) tries to undo a failed change. Make `BookCollection` responsible for preserving the previous state on all three operations.
- [ ] **Use a predictable data location.** [books.py:5](books.py#L5) resolves `data.json` from the launch directory. Running the same script elsewhere can open a different collection. Choose a stable default and allow callers to supply a path.
- [ ] **Validate new books consistently.** [book_app.py:32-41](book_app.py#L32-L41) accepts blank titles and authors, turns a blank year into `0` and allows negative years. Define rules for unknown values and enforce them in `BookCollection`. Keep existing incomplete records, such as [Mysterious Book](data.json#L26-L31), recoverable.
- [ ] **Report removal accurately.** [book_app.py:44-50](book_app.py#L44-L50) ignores `remove_book()`'s result. Reject blank titles and distinguish a successful removal from a missing book. Explain which copy will be removed when titles repeat.
- [ ] **Signal command failures.** [book_app.py:101-126](book_app.py#L101-L126) returns success even for unknown commands and handled errors. Return a nonzero exit code on failure, send errors to standard error and handle interrupted input without a traceback.

## Medium (performance, maintainability)

- [ ] **Search once when marking a book read.** [handle_read()](book_app.py#L53-L75) and [mark_as_read()](books.py#L53-L59) both scan the collection. Have one operation distinguish missing, already read and updated books while preserving first-match behavior.
- [ ] **Protect collection contents.** [list_books()](books.py#L44-L45) returns the internal list. A caller can clear it without saving, then accidentally persist the deletion later. Return a snapshot and decide whether callers may edit individual books.
- [ ] **Consolidate book displays.** [show_books()](book_app.py#L9-L21) and [print_books()](utils.py#L28-L36) use different headings, status markers and empty messages. Use one formatter for `list` and `find`, preserving the current command output.
- [ ] **Remove or align unused input helpers.** [utils.py:1-25](utils.py#L1-L25) offers a separate menu, accepts any choice and substitutes `0` for nonnumeric years. The active CLI bypasses these helpers. Keep one input path and one set of validation rules.
- [ ] **Cover storage and command failures.** [Collection tests](tests/test_books.py) start with valid JSON. [CLI tests](tests/test_book_app.py) simulate a failed `read` save but do not exercise partial writes. Add cases for missing and damaged files, rejected input, failed writes, removal feedback and exit codes.

## Low (style, minor improvements)

- [ ] **Complete type hints.** Add missing parameter and return types in [book_app.py](book_app.py), [utils.py](utils.py) and the initialization and storage methods in [books.py](books.py).
- [ ] **Separate test tools from app dependencies.** [pyproject.toml](pyproject.toml) requires pytest even for users who only run the app. Make it a test dependency and document how to install it.
- [ ] **Improve setup and recovery guidance.** [README.md](README.md) lists commands but omits the Python 3.10+ requirement, where the app looks for data and how to back up a damaged file before retrying.
