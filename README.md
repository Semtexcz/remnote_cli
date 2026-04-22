# Remnote CLI Tooling

Remnote tooling for exports.

## Installation

Install the package with `pipx` if you want the CLI available globally in an isolated environment:

```bash
pipx install .
```

If `pipx` is not installed yet:

```bash
python3 -m pip install --user pipx
python3 -m pipx ensurepath
```

After installation, the main command is:

```bash
remnote-cli
```

You can also run the legacy script name:

```bash
remnote-cli-tooling
```

## Structure

- `product/` — features, PRDs, user stories
- `project/` — backlog and workflow tracking
- `docs/` — architecture, vision, decisions, task sequencing
- `src/` — runtime implementation
- `tests/` — behavioral validation

## AI-First Workflow

1. Define product intent in `product/`
2. Capture architecture boundaries in `docs/`
3. Break work into scoped tasks in `project/backlog/`
4. Follow `docs/TASK_SEQUENCE.md`
5. Implement in `src/remnote_cli_tooling/`
6. Validate with `poetry run pytest`

For the full human-oriented playbook, see `docs/WORKFLOW.md`.

## Getting Started

```bash
poetry install
poetry run pytest
poetry run remnote-cli --help
```

## Usage

The CLI currently provides the `download-remnote-assets` command.

Run it from a directory that contains both:

- `rem.json`
- `knowledgebase_local_stored_data.json`

Show available commands:

```bash
remnote-cli --help
```

Show command-specific help:

```bash
remnote-cli download-remnote-assets --help
```

Download discovered assets into the default `downloaded_assets/` directory:

```bash
remnote-cli download-remnote-assets
```

Write only the manifest without downloading files:

```bash
remnote-cli download-remnote-assets --dry-run
```

Choose a custom target directory and worker count:

```bash
remnote-cli download-remnote-assets --output-dir assets --workers 4
```

Redownload files even if they already exist:

```bash
remnote-cli download-remnote-assets --force
```
