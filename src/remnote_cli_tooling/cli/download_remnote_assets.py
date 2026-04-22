"""Click command for downloading RemNote export assets."""

from __future__ import annotations

from pathlib import Path

import click

from remnote_cli_tooling.services.remnote_assets import (
    build_dry_run_records,
    discover_assets,
    download_assets,
    load_json,
    write_manifest,
)


def print_summary(records: list[dict[str, object]], manifest_path: Path) -> None:
    """Print a concise summary of the download result."""

    downloaded = sum(1 for item in records if item["status"] == "downloaded")
    skipped = sum(1 for item in records if item["status"] == "skipped_existing")
    errors = sum(1 for item in records if item["status"] == "error")

    click.echo(f"Assets discovered: {len(records)}")
    click.echo(f"Downloaded: {downloaded}")
    click.echo(f"Skipped existing: {skipped}")
    click.echo(f"Errors: {errors}")
    click.echo(f"Manifest: {manifest_path}")


@click.command("download-remnote-assets")
@click.option(
    "--output-dir",
    default="downloaded_assets",
    show_default=True,
    type=click.Path(path_type=Path, file_okay=False),
    help="Target directory for downloaded files.",
)
@click.option(
    "--workers",
    default=8,
    show_default=True,
    type=click.IntRange(min=1),
    help="Number of parallel downloads.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Redownload files even if they already exist.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Only list discovered assets and write the manifest.",
)
@click.option(
    "--timeout",
    default=60.0,
    show_default=True,
    type=float,
    help="HTTP timeout in seconds.",
)
def download_remnote_assets_command(
    output_dir: Path, workers: int, force: bool, dry_run: bool, timeout: float
) -> None:
    """Download external RemNote assets referenced by the current export directory."""

    cwd = Path.cwd()
    rem_path = cwd / "rem.json"
    kb_local_path = cwd / "knowledgebase_local_stored_data.json"

    if not rem_path.exists():
        raise click.ClickException("Missing rem.json in current directory.")
    if not kb_local_path.exists():
        raise click.ClickException(
            "Missing knowledgebase_local_stored_data.json in current directory."
        )

    rem_data = load_json(rem_path)
    kb_local_data = load_json(kb_local_path)
    assets = discover_assets(rem_data, kb_local_data)

    if dry_run:
        records = build_dry_run_records(assets, output_dir)
    else:
        with click.progressbar(
            length=len(assets),
            label="Downloading assets",
            show_eta=True,
            show_percent=True,
        ) as progress_bar:
            records = download_assets(
                assets=assets,
                output_dir=output_dir,
                workers=workers,
                force=force,
                timeout=timeout,
                progress_callback=lambda: progress_bar.update(1),
            )

    manifest_path = write_manifest(output_dir, records)
    print_summary(records, manifest_path)
