"""
Tests for add_rows() divider support.

Most of these tests are expected to FAIL on the unmodified codebase and
PASS once the feature is properly implemented.
"""
from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest

from prettytable import PrettyTable, TableStyle

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).parent.parent


def _src_file() -> Path:
    return REPO_ROOT / "src" / "prettytable" / "prettytable.py"


# ---------------------------------------------------------------------------
# Functional tests — all rely on add_rows() accepting a divider= keyword.
# They will raise TypeError on the unmodified code.
# ---------------------------------------------------------------------------


class TestAddRowsDividerFunctional:
    """Core behaviour of add_rows(..., divider=True)."""

    EXPECTED = """
┌──────────┬──────────┬──────────┐
│ Field 1  │ Field 2  │ Field 3  │
├──────────┼──────────┼──────────┤
│ value 4  │ value 5  │ value 6  │
│ value 7  │ value 8  │ value 9  │
├──────────┼──────────┼──────────┤
│ value 10 │ value 11 │ value 12 │
└──────────┴──────────┴──────────┘
""".strip()

    ROWS = [
        ["value 4", "value 5", "value 6"],
        ["value 7", "value 8", "value 9"],
        ["value 10", "value 11", "value 12"],
    ]

    def test_add_rows_accepts_divider_keyword(self) -> None:
        """add_rows() must accept a divider keyword argument without raising."""
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        # This call must not raise TypeError
        table.add_rows(self.ROWS[:2], divider=True)
        table.add_rows(self.ROWS[2:])

    def test_divider_appears_after_last_row_of_batch(self) -> None:
        """A dividing line is drawn after the last row added by the batch."""
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        table.add_rows(self.ROWS[:2], divider=True)
        table.add_rows(self.ROWS[2:])
        assert table.get_string().strip() == self.EXPECTED

    def test_add_rows_divider_matches_add_row_divider(self) -> None:
        """Result equals manually calling add_row(..., divider=True) on the last row."""
        table_manual = PrettyTable()
        table_manual.set_style(TableStyle.SINGLE_BORDER)
        table_manual.add_row(self.ROWS[0])
        table_manual.add_row(self.ROWS[1], divider=True)
        table_manual.add_row(self.ROWS[2])

        table_batch = PrettyTable()
        table_batch.set_style(TableStyle.SINGLE_BORDER)
        table_batch.add_rows(self.ROWS[:2], divider=True)
        table_batch.add_rows(self.ROWS[2:])

        assert table_batch.get_string() == table_manual.get_string()

    def test_multiple_batches_each_with_divider(self) -> None:
        """Multiple consecutive add_rows calls each with divider=True all draw lines."""
        all_rows = [
            ["A1", "A2", "A3"],
            ["B1", "B2", "B3"],
            ["C1", "C2", "C3"],
        ]
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        table.add_rows([all_rows[0]], divider=True)
        table.add_rows([all_rows[1]], divider=True)
        table.add_rows([all_rows[2]])

        output = table.get_string()
        # There should be two divider lines between data rows (two ├...┤ lines after header)
        # Count the ├──┤ rows: 1 after header + 2 between sections = 3 total
        inner_divider_lines = [
            line for line in output.splitlines()
            if line.startswith("├") and line.endswith("┤")
        ]
        assert len(inner_divider_lines) == 3, (
            f"Expected 3 inner divider lines (1 header + 2 section), got {len(inner_divider_lines)}"
        )

    def test_no_divider_by_default(self) -> None:
        """add_rows() without divider parameter does not add a dividing line."""
        table_with = PrettyTable()
        table_with.set_style(TableStyle.SINGLE_BORDER)
        table_with.add_rows(self.ROWS[:2], divider=False)
        table_with.add_rows(self.ROWS[2:])

        table_without = PrettyTable()
        table_without.set_style(TableStyle.SINGLE_BORDER)
        table_without.add_rows(self.ROWS[:2])
        table_without.add_rows(self.ROWS[2:])

        assert table_with.get_string() == table_without.get_string()

    def test_divider_only_on_last_row_not_every_row(self) -> None:
        """Only the last row of a batch gets a divider, not intermediate rows."""
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        table.add_rows(self.ROWS[:2], divider=True)
        table.add_rows(self.ROWS[2:])

        output = table.get_string()
        lines = output.splitlines()
        data_lines = [l for l in lines if l.startswith("│")]
        # Row 0 (value 4) should NOT be followed immediately by a divider row
        # Row 1 (value 7) SHOULD be followed by a divider row
        for i, line in enumerate(lines):
            if "value 4" in line:
                # next non-empty line should be a data row, not a divider
                next_line = lines[i + 1]
                assert next_line.startswith("│"), (
                    f"Expected data row after 'value 4', got: {next_line}"
                )
            if "value 7" in line:
                next_line = lines[i + 1]
                assert next_line.startswith("├"), (
                    f"Expected divider row after 'value 7', got: {next_line}"
                )

    def test_add_rows_without_divider_still_works(self) -> None:
        """Basic add_rows() usage (no divider) is not broken by the change."""
        table = PrettyTable()
        table.field_names = ["x", "y"]
        table.add_rows([[1, 2], [3, 4], [5, 6]])
        assert table.rowcount == 3

    def test_divider_survives_get_string_call(self) -> None:
        """Calling get_string() twice gives identical output (divider state is stable)."""
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        table.add_rows(self.ROWS[:2], divider=True)
        table.add_rows(self.ROWS[2:])
        assert table.get_string() == table.get_string()

    def test_divider_default_is_false_keyword_only(self) -> None:
        """divider must be keyword-only (after *) so positional misuse is caught."""
        table = PrettyTable()
        table.set_style(TableStyle.SINGLE_BORDER)
        with pytest.raises(TypeError):
            # Passing divider positionally should fail
            table.add_rows(self.ROWS[:2], True)  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# Documentation / annotation checks — fail before the fix
# ---------------------------------------------------------------------------


class TestAddRowsDocAndAnnotations:
    """Verify that add_rows() has the updated docstring and type annotations."""

    def _get_add_rows(self):
        from prettytable import PrettyTable
        return PrettyTable.add_rows

    def test_add_rows_docstring_mentions_divider(self) -> None:
        """add_rows() docstring must document the divider parameter."""
        method = self._get_add_rows()
        doc = inspect.getdoc(method) or ""
        assert "divider" in doc.lower(), (
            f"add_rows() docstring does not mention 'divider'. Current docstring:\n{doc}"
        )

    def test_add_rows_signature_has_divider_parameter(self) -> None:
        """add_rows() must have a 'divider' parameter in its signature."""
        method = self._get_add_rows()
        sig = inspect.signature(method)
        assert "divider" in sig.parameters, (
            f"add_rows() signature has no 'divider' parameter. Signature: {sig}"
        )

    def test_add_rows_divider_has_bool_annotation(self) -> None:
        """The divider parameter of add_rows() must be annotated as bool."""
        method = self._get_add_rows()
        sig = inspect.signature(method)
        param = sig.parameters.get("divider")
        assert param is not None, "No 'divider' parameter found in add_rows()"
        annotation = param.annotation
        # Under `from __future__ import annotations` annotations are stored as strings
        assert annotation is bool or annotation == "bool", (
            f"Expected 'divider' annotation to be bool, got: {annotation}"
        )

    def test_add_rows_divider_default_is_false(self) -> None:
        """The divider parameter must default to False."""
        method = self._get_add_rows()
        sig = inspect.signature(method)
        param = sig.parameters.get("divider")
        assert param is not None, "No 'divider' parameter found in add_rows()"
        assert param.default is False, (
            f"Expected default False, got: {param.default}"
        )

    def test_add_rows_divider_is_keyword_only(self) -> None:
        """divider must be a keyword-only parameter."""
        method = self._get_add_rows()
        sig = inspect.signature(method)
        param = sig.parameters.get("divider")
        assert param is not None, "No 'divider' parameter found in add_rows()"
        assert param.kind == inspect.Parameter.KEYWORD_ONLY, (
            f"Expected KEYWORD_ONLY, got: {param.kind}"
        )


# ---------------------------------------------------------------------------
# CHANGELOG check — must fail before the fix is documented
# ---------------------------------------------------------------------------


class TestChangelog:
    def test_changelog_mentions_add_rows_divider_feature(self) -> None:
        """CHANGELOG must contain a description of the add_rows() divider feature."""
        changelog_path = REPO_ROOT / "CHANGELOG.md"
        assert changelog_path.exists(), f"CHANGELOG.md not found at {changelog_path}"
        content = changelog_path.read_text(encoding="utf-8")
        # At minimum the CHANGELOG should reference add_rows and divider in proximity
        has_add_rows = "add_rows" in content
        has_divider = "divider" in content.lower()
        assert has_add_rows and has_divider, (
            "CHANGELOG.md does not describe the add_rows() divider feature. "
            f"(add_rows mentioned: {has_add_rows}, divider mentioned: {has_divider})"
        )

    def test_changelog_has_entry_for_new_feature(self) -> None:
        """CHANGELOG must have a section or bullet that pairs 'add_rows' with 'divider'."""
        changelog_path = REPO_ROOT / "CHANGELOG.md"
        content = changelog_path.read_text(encoding="utf-8")
        # Look for a line/paragraph that mentions both
        combined = re.search(r"add_rows[^.]*divider|divider[^.]*add_rows", content, re.IGNORECASE)
        assert combined is not None, (
            "CHANGELOG.md does not appear to have an entry that links 'add_rows' "
            "and 'divider' in the same context."
        )


# ---------------------------------------------------------------------------
# README check — must fail before documentation is updated
# ---------------------------------------------------------------------------


class TestReadme:
    def test_readme_mentions_add_rows_with_divider(self) -> None:
        """README must document that add_rows() accepts a divider argument."""
        readme_path = REPO_ROOT / "README.md"
        assert readme_path.exists(), f"README.md not found at {readme_path}"
        content = readme_path.read_text(encoding="utf-8")
        # The README should mention add_rows() together with divider
        combined = re.search(r"add_rows[^.]*divider|divider[^.]*add_rows", content, re.IGNORECASE)
        assert combined is not None, (
            "README.md does not document the divider argument for add_rows(). "
            "Please update the 'Adding sections to a table' section."
        )
