"""Tests for the RemNote asset download CLI and service logic."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from remnote_cli_tooling.main import cli
from remnote_cli_tooling.services import remnote_assets
from remnote_cli_tooling.services.remnote_assets import AssetRef, discover_assets


def test_discover_assets_combines_urls_and_placeholders() -> None:
    """The service should discover supported asset references and deduplicate them."""

    rem_data = {
        "content": [
            "https://remnote-user-data.s3.amazonaws.com/file-a.png#fragment",
            "%LOCAL_FILE%file-b.pdf",
            "https://example.com/ignore-me.png",
            "duplicate https://remnote-user-data.s3.amazonaws.com/file-a.png",
        ]
    }
    kb_local_data = {
        "docs": [
            {
                "key": "filesWaitingToUploadRoutesDict",
                "value": {
                    "%LOCAL_FILE%file-c.mp4": "/tmp/file-c.mp4",
                    "ignored": "/tmp/ignored",
                },
            }
        ]
    }

    assets = discover_assets(rem_data, kb_local_data)

    assert [asset.filename for asset in assets] == [
        "file-a.png",
        "file-b.pdf",
        "file-c.mp4",
    ]


def test_download_command_writes_manifest_in_dry_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Click command should produce a manifest from local export files."""

    (tmp_path / "rem.json").write_text(
        json.dumps({"content": ["%LOCAL_FILE%example.png"]}),
        encoding="utf-8",
    )
    (tmp_path / "knowledgebase_local_stored_data.json").write_text(
        json.dumps({"docs": []}),
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)

    runner = CliRunner()
    result = runner.invoke(
        cli,
        ["download-remnote-assets", "--dry-run", "--output-dir", "assets"],
        catch_exceptions=False,
    )

    manifest = json.loads((tmp_path / "assets" / "manifest.json").read_text(encoding="utf-8"))

    assert result.exit_code == 0
    assert "Assets discovered: 1" in result.output
    assert manifest["asset_count"] == 1
    assert manifest["assets"][0]["status"] == "dry_run"


def test_download_command_requires_export_files() -> None:
    """The Click command should fail clearly when export files are missing."""

    runner = CliRunner()
    result = runner.invoke(
        cli,
        ["download-remnote-assets"],
        catch_exceptions=False,
    )

    assert result.exit_code != 0
    assert "Missing rem.json in current directory." in result.output


def test_download_assets_reports_progress(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The downloader should invoke the progress callback once per completed asset."""

    assets = [
        AssetRef(url="https://example.com/a", filename="a.png", source="rem.json", kind="s3_url"),
        AssetRef(url="https://example.com/b", filename="b.png", source="rem.json", kind="s3_url"),
    ]
    completed: list[str] = []

    def fake_download_one(
        asset: AssetRef, output_dir: Path, force: bool, timeout: float
    ) -> dict[str, object]:
        return {
            "url": asset.url,
            "filename": asset.filename,
            "source": asset.source,
            "kind": asset.kind,
            "path": str(output_dir / asset.filename),
            "status": "downloaded",
        }

    monkeypatch.setattr(remnote_assets, "download_one", fake_download_one)

    records = remnote_assets.download_assets(
        assets=assets,
        output_dir=tmp_path,
        workers=2,
        force=False,
        timeout=30.0,
        progress_callback=lambda: completed.append("done"),
    )

    assert len(records) == 2
    assert completed == ["done", "done"]
