---
title: "Decision: Build manage-rclone"
description: Build manage-rclone, which installs, verifies and switches rclone releases in the user's home directory, verifying rclone's DSA and SHA-1 clearsigned checksums for one pinned key and cross-checking GitHub's asset digests.
version: 0.1.2
status: provisional
path: lang/en/docs/decisions/0001--build-manage-rclone-v0-1-2.md
date: 2026-12-05
language: en-CA
---

# Decision: Build manage-rclone

Version: 0.1.2
Status: Proposed
Style Guide: style-guide--technical-documentation-for-technologists-v0-5-0

## Context

`osat-fluent-rclone-tool` installs rclone with `install-rclone.py`. Its README says downloads are checked with PGP, but the script never checks the signature. This repository replaces it with a manager modelled on `osat-manager-restic`.

rclone is an OSAT Fluent Archetype 5 tool, a self-contained binary. For each release it publishes one zip per platform, `rclone-v<version>-<os>-<arch>.zip`, holding the binary in a directory of the same name, and a `SHA256SUMS` file. Running `rclone version` prints `rclone v<version>` on its first line.

On 2026-12-05 the latest release was v1.76.0, published 2026-11-06, with 51 assets on GitHub. Checks made that day:

| Check | Result |
| :-- | :-- |
| `SHA256SUMS` | Clearsigned, `Hash: SHA1`, lists 47 files |
| Signature packet | Version 4, DSA (algorithm 17), SHA-1 (algorithm 2), class 0x01 (canonical text), issuer fingerprint in the hashed area |
| Signing key | `FBF7 37EC E9F8 AB18 604B D2AC 9393 5E02 FF3B 54FA`, Nick Craig-Wood, DSA 1024, created 2001 |
| Key fingerprint from `key.rclone.org` TXT record | Matches |
| Key fingerprint from keyserver.ubuntu.com | Matches |
| `gpg --verify` | Good signature |
| GitHub `digest` for each asset | Present for every asset of the last six releases, and equal to `SHA256SUMS` for all 47 files listed |
| `downloads.rclone.org/v1.76.0/SHA256SUMS` | Byte for byte the same as GitHub's |

osat-manager-restic's verifier, `openpgp.py`, accepts only RSA, SHA-256 or stronger, and binary signatures (class 0x00). None of these match what rclone publishes.

## Decision

Build `manage-rclone` from osat-manager-restic, with these choices.

- **One job.** `manage-rclone` installs, verifies, switches and removes rclone releases in the user's home directory without root. It never touches rclone's configuration, remotes or data, and does not use `rclone selfupdate`.
- **Verify the signature as published, for one key only.** The verifier reads the clearsigned `SHA256SUMS`, computes the canonical-text hash of its signed text, and checks the DSA signature against the key pinned in `manager.yaml` by fingerprint. SHA-1 is accepted only because `manager.yaml` names it in `signature_hash_exception: sha1` for that key. Without the exception, a SHA-1 signature fails, as it does for restic. Any other algorithm, hash or signature class fails.
- **Cross-check the GitHub digest.** After the signature and the SHA-256 from `SHA256SUMS` both pass, the asset's SHA-256 must also equal the `digest` that the GitHub API reports for it. Both results are recorded in `provenance.json`. The digest is a second, independent check, not a replacement for the signature.
- **Verify in the standard library, not with gpg.** `openpgp.py` checks the signature itself, using only Python's standard library, and accepts only what rclone publishes from the pinned key. We considered calling `gpg` or `gpgv` and rejected it: it is rarely installed on Windows and not always on macOS, pinning one key would mean managing a keyring for each user, and it is more lenient than the rules below, accepting text before or after the signed message, a missing `Hash:` header, a second signature block and an unescaped dashed line. We considered a Python OpenPGP library and rejected it, since the manager must run on a bare Python with nothing installed first. We considered using `gpgv` where present and our own verifier elsewhere, and rejected it, since two verifiers would disagree on edge cases. The cost is about 500 lines of security-critical code this repository owns, checked against `gpg --verify` on every test vector and reviewed independently before any tag.
- **Strict parsing.** The `Hash:` header must name the hash the signature uses. Text after the signature block, unsigned text before the signed message, dash-escape errors and any control character other than tab, such as a lone CR, all fail. Malformed or truncated input fails closed.
- **Extract one file.** From the zip, the manager takes only `rclone-v<version>-<os>-<arch>/rclone` (`rclone.exe` on Windows), refuses any member whose path would leave the target directory, and then requires `rclone version` to print `rclone v<version>`.
- **Download from GitHub releases.** Assets come from `https://github.com/rclone/rclone/releases/download/v{version}/{file}`, so the GitHub digest applies. `downloads.rclone.org` serves the same `SHA256SUMS` and stays the source for the manual instructions in osat-fluent-rclone-tool.
- **Platforms.** `manager.yaml` lists Linux amd64 and arm64, macOS amd64 and arm64 (`osx` in asset names), and Windows amd64. Only Linux amd64 is tested end to end for 0.1.0.
- **Install root.** `osat/rclone` in each platform's per-user data directory, as for restic.
- **Reuse before writing.** `manifest.py`, `platforms.py`, `cli.py` and `errors.py` are copied from restic and only renamed. New code goes only where rclone forces it: clearsign parsing, DSA, canonical text, the hash exception, single-file extraction and the digest check.
- **Independent review.** A reviewer who did not write `openpgp.py` reviews it before any tag. Every test vector's verdict is confirmed with `gpg --verify`.
- **Licence.** Code is GPL-3.0-or-later and documentation CC BY 4.0, recorded in `REUSE.toml`. The upstream rclone test vector keeps its MIT licence.
- **Nothing from uc-automa or uc-portage.** Files and references that osat-manager-restic carries from either project are left out of the port.

## Consequences

- DSA 1024 and SHA-1 are weak. The exception is limited to one key in one manifest, and a change to the key or the exception is a reviewed change to `manager.yaml`.
- A compromise of the GitHub release alone, or of the signing key alone, is caught. A compromise of both is not.
- If rclone moves to a stronger key, the exception is removed and the new key pinned.
- macOS and Windows stay untested end to end until a later version.

## References

- rclone release v1.76.0, https://github.com/rclone/rclone/releases/tag/v1.76.0, read 2026-12-05.
- rclone downloads, https://rclone.org/downloads/, read 2026-12-05.
- `../../sessions/2026-12-05--15-35-06-opus-5.5-osat-manager-rclone-manager-plan-and-kickoff.md`, the kickoff for this work.

## License

This document, *Decision: Build manage-rclone*, by **Christopher Steel**, with AI assistance from **Claude Opus 5.5 (Anthropic)**, is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).

![CC License](https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/by.svg)

## Changelog

| Version | Date       | Change |
| :------ | :--------- | :----- |
| 0.1.2   | 2026-12-05 | Strict parsing refuses control characters other than tab, after the independent review of `openpgp.py` |
| 0.1.1   | 2026-12-05 | Added why the signature is verified in the standard library rather than with gpg |
| 0.1.0   | 2026-12-05 | First version, rebuilt from the kickoff's decisions and the Phase 1 survey |
