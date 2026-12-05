# Changelog

All notable changes to this repository are recorded here, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The repository follows [Semantic Versioning](https://semver.org/).

Write entries in the Unreleased section below as work happens. `scripts/cut-release.py` turns that section into a dated version section when a release is cut.

## [Unreleased]

### Added

- Decision 0001: build manage-rclone, verifying rclone's DSA and SHA-1 clearsigned `SHA256SUMS` for one pinned key and cross-checking GitHub's asset digests.
- The plan and kickoff for manage-rclone 0.1.0.
- Licensing: GPL-3.0-or-later for code and CC BY 4.0 for documentation, in `LICENSE`, `LICENSES/` and `REUSE.toml`.
- `manager.yaml`: rclone's sources, the pinned DSA signing key with its SHA-1 exception, the GitHub digest check, platforms and install locations.
- `manage-rclone`, in `lib/osat_manager_rclone/`, ported from osat-manager-restic: install, switch, aliases, remove, offline restore from the verified archive, self-install and uninstall. Verification reads rclone's clearsigned `SHA256SUMS` (DSA, canonical text, SHA-1 only under the pinned key's exception), checks each asset against the signed text alone, and cross-checks GitHub's SHA-256 digest; `provenance.json` records both.
- An offline unit suite, ported from osat-manager-restic: fake releases built in memory and clearsigned with a throwaway DSA key as rclone signs; rclone's real v1.76.0 `SHA256SUMS`; RSA, DSA and clearsigned vectors, each verdict confirmed with `gpg --verify`, where every difference from gpg is a named policy; truncation and mutation tests; refusals for SHA-1 without the exception, a wrong `Hash:` header, unsigned text before or after the message, dash-escape errors and a GitHub digest that disagrees or is missing.
- `CLAUDE.md`, the automa documents under `lang/en/docs/automa/`, `pyproject.toml`, `.editorconfig` and `.gitattributes`.
