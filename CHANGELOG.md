## [0.3.1] - 2026-04-22

### Changed

- Added a progress bar to the `download-remnote-assets` command so parallel downloads report completion status while they run.

## [0.3.0] - 2026-04-22

### Added

- A new `remnote-cli` entry point that exposes the package CLI through Click.

### Changed

- Reworked the RemNote asset downloader into a thin Click command backed by separated service-layer logic.

## [0.2.0] - 2026-04-21

### Added

- Copier template configuration with a minimal variable set for project identity and Python packaging.
- Template usage and maintenance documentation for generating and updating projects.
- A workflow playbook that explains how to move from idea to implementation and how to use the Markdown artifacts with an AI agent.

### Changed

- Generalized starter metadata, README, CI, and package layout for Copier-based project generation.
- Replaced the concrete starter package path with a templated `src/{{package_name}}/` structure.

### Fixed

- Corrected `AGENTS.md` references to the actual `docs/ARCHITECTURE.md` path.
