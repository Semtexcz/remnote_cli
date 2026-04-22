"""Backward-compatible module entry point for the asset download command."""

from remnote_cli_tooling.cli.download_remnote_assets import (
    download_remnote_assets_command,
)


def main() -> int:
    """Run the download command as a standalone CLI."""

    download_remnote_assets_command.main(standalone_mode=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
