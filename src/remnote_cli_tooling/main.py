"""Main Click entry point for Remnote CLI tooling."""

from __future__ import annotations

import click

from remnote_cli_tooling.cli.download_remnote_assets import (
    download_remnote_assets_command,
)


@click.group(invoke_without_command=True)
@click.pass_context
def cli(context: click.Context) -> None:
    """Run Remnote CLI tooling commands."""

    if context.invoked_subcommand is None:
        click.echo(context.get_help())


cli.add_command(download_remnote_assets_command)


def main() -> None:
    """Run the package command-line interface."""

    cli()
