"""Smoke tests for the package CLI entry point."""

from click.testing import CliRunner

from remnote_cli_tooling.main import cli


def test_main_shows_help() -> None:
    """The top-level CLI should show its help when run without a subcommand."""

    runner = CliRunner()
    result = runner.invoke(cli)

    assert result.exit_code == 0
    assert "download-remnote-assets" in result.output
