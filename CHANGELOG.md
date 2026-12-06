# Changelog

All notable changes to this repository are recorded here, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The repository follows [Semantic Versioning](https://semver.org/).

Write entries in the Unreleased section below as work happens. `scripts/cut-release.py` turns that section into a dated version section when a release is cut.

## [Unreleased]

## [0.1.2] - 2026-12-06

### Changed

- The usage guide, now `lang/en/docs/guides/usage/using-manage-rclone-v0-1-7.md`, and the README name 0.1.2 in their examples and status, and say releases are unsigned by default. The README had still said 0.1.0 was in development.
- `ROADMAP.md` adds signed releases of manage-rclone, and removing the last installed version while keeping the manager.

## [0.1.1] - 2026-12-06

### Changed

- `scripts/publish-release.py` publishes unsigned by default. `--sign` signs `SHA256SUMS` and fails if no usable gpg key is available; `--no-sign` remains, naming the default.
- The usage guide, now `lang/en/docs/guides/usage/using-manage-rclone-v0-1-5.md`, installs the manager from a release with a `SHA256SUMS` check by default. Checking the signature, `SHA256SUMS.asc`, is optional and applies only to releases that publish one. 0.1.0 is unsigned.

## [0.1.0] - 2026-12-05

### Fixed

- After GPT-6.2's review of the manager at `0361ba4`, in `lang/en/docs/reviews/`:
  - The shell launchers quote every path and message with `shlex.quote`, so an install root holding `'` no longer breaks them.
  - A version or alias name with a trailing newline is refused: the checks use `fullmatch`.
  - Archived downloads and launchers are written to a new file and renamed into place, so an interrupted write leaves no partial file.
  - A symlink at a launcher's path is refused rather than followed, and protecting or unprotecting a tree never changes what a symlink in it points to.
- After the reviews of `openpgp.py` by GPT-6.2 and Ossington-5, in `lang/en/docs/reviews/`:
  - `--install` with no version refuses a "latest" release older than the newest version installed, naming the command that installs it anyway.
  - Armor must stand alone, with a blank line after its headers; text before or after it is refused.
  - A clock that is not a finite number is refused, and a signature expires at its expiry time rather than a second after.
  - Only empty lines may follow a clearsigned message's signature, and a CR is accepted only before LF, at the end of the message too.
  - A damaged `state.json` is reported with its path rather than a traceback.
  - A unit test checks that the pinned key's p and q are prime, of 1024 and 160 bits, with g and y of order q.
- A signed line in `SHA256SUMS` holding a lone CR or another control character other than tab is refused. gpg reads such a line as one, while the manager split it into two, so the manager could take a hash from a line a person checking with gpg would read differently. Found by the independent review of `openpgp.py`; it needs content the pinned key signed.
- An archived asset whose `SHA256SUMS` is missing is refused with a message naming the folder, rather than a Python traceback.
- The health check runs `rclone version --config` with a file that never exists, because rclone creates its config directory whenever it runs; the first Linux end-to-end run found `~/.config/rclone/` left behind.

### Added

- Decision 0001: build manage-rclone, verifying rclone's DSA and SHA-1 clearsigned `SHA256SUMS` for one pinned key and cross-checking GitHub's asset digests.
- The plan and kickoff for manage-rclone 0.1.0.
- Licensing: GPL-3.0-or-later for code and CC BY 4.0 for documentation, in `LICENSE`, `LICENSES/` and `REUSE.toml`.
- `manager.yaml`: rclone's sources, the pinned DSA signing key with its SHA-1 exception, the GitHub digest check, platforms and install locations.
- `manage-rclone`, in `lib/osat_manager_rclone/`, ported from osat-manager-restic: install, switch, aliases, remove, offline restore from the verified archive, self-install and uninstall. Verification reads rclone's clearsigned `SHA256SUMS` (DSA, canonical text, SHA-1 only under the pinned key's exception), checks each asset against the signed text alone, and cross-checks GitHub's SHA-256 digest; `provenance.json` records both.
- An offline unit suite, ported from osat-manager-restic: fake releases built in memory and clearsigned with a throwaway DSA key as rclone signs; rclone's real v1.76.0 `SHA256SUMS`; RSA, DSA and clearsigned vectors, each verdict confirmed with `gpg --verify`, where every difference from gpg is a named policy; truncation and mutation tests; refusals for SHA-1 without the exception, a wrong `Hash:` header, unsigned text before or after the message, dash-escape errors and a GitHub digest that disagrees or is missing.
- The Linux end-to-end scenario, `tests/e2e_scenario.py`, ported from osat-manager-restic, and `tests/e2e/linux/run-incus.sh`, which runs it as an ordinary user in an Incus container restored to a clean snapshot, with the network cut for the offline step.
- The rclone launchers refuse `rclone selfupdate`, which would replace a verified binary in place and whose error advises running it as root; they point to `manage-rclone --install`. `manager.yaml` names the refused subcommand.
- The usage guide, `lang/en/docs/guides/usage/using-manage-rclone-v0-1-3.md`, including moving from a manual install and updating without `selfupdate`; a README with the platform status; the roadmap.
- A template for security review records, in `lang/en/docs/reviews/`, and records of three reviews of `openpgp.py`: by Claude Opus 5.5 at `1f0c836`, and by GPT-6.2 (OpenAI) and Ossington-5 (Augure) at `a00481b`, with the maintainer's responses, and GPT-6.2's evidence script and its output, the script under GPL-3.0-or-later.
- GPT-6.2's second review, of `openpgp.py` and `manager.py` at `0361ba4`, with its evidence, the maintainer's response and the reviewer's follow-up.
- `SECURITY.md`, the procedure for withdrawing trust from rclone's signing key.
- The usage guide, now 0.1.3, covers moving from osat-fluent-rclone-tool's installer: its wrapper reads `~/.config/rclone-tool/env`, whose variables must move to the shell's startup file, and its directories can be removed afterwards.
- `CLAUDE.md`, the automa documents under `lang/en/docs/automa/`, `pyproject.toml`, `.editorconfig` and `.gitattributes`.
