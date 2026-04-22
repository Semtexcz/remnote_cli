"""Smoke tests for the generated CLI entry point."""

from remnote_cli_tooling.main import main


def test_main_runs(capsys) -> None:
    """The starter CLI should execute without errors."""
    main()
    captured = capsys.readouterr()
    assert "Remnote CLI Tooling running" in captured.out
