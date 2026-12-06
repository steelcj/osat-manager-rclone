---
title: Review of openpgp.py by Claude Opus 5.5
description: A security review of the OpenPGP verifier at commit 1f0c836 by a fresh Claude Opus 5.5 agent, which found no way to get an unsigned line accepted and one low finding, since fixed.
version: 0.1.0
status: provisional
path: lang/en/docs/reviews/2026-12-05--review-of-openpgp-by-claude-opus-5-5-v0-1-0.md
date: 2026-12-05
language: en-CA
---

# Review of openpgp.py by Claude Opus 5.5

Version: 0.1.0
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0-5-0

## Abstract

A fresh Claude Opus 5.5 agent reviewed `lib/osat_manager_rclone/openpgp.py`, and how `manager.py` uses it, at commit `1f0c836`. It found no way to get a `SHA256SUMS` line accepted that the pinned key did not sign, nor SHA-1 accepted without the exception. It found one low finding, a signed line holding a control character, which gpg reads as one line and the manager read as two, fixed in `a00481b`. Its verdict was fit for a 0.1.0 release. The reviewer is the same model as the author, so this review does not meet the requirement for a review by a person or a different model.

## Reviewer

| Field | Value |
| :-- | :-- |
| Reviewer | Claude Opus 5.5 (`claude-opus-5-5`), started as a new agent by the authoring session |
| Relation to the author | Same model as the author. A separate agent, with none of the authoring conversation |
| Given | The repository at the commit, a statement of what the verifier must accept and refuse, the standards to check against, and the questions below. Not the design history, nor the reasons for the tests |
| Dates | 2026-12-05, one session of about seven minutes |
| Recorded by | The authoring session, Claude Opus 5.5, from the reviewer's written report. The maintainer's response and the corrections in it are the authoring session's |

## Scope

- Commit: `1f0c836ba38a980ceab3f679066e67a2619d121c`. `openpgp.py`, `manager.py` and `manager.yaml` are unchanged in `8dbafb4`, the branch head when the review finished.
- Reviewed:
  - `lib/osat_manager_rclone/openpgp.py`, in full.
  - `lib/osat_manager_rclone/manager.py`: `verify_files`, `github_digest`, `acquire`, `extract` and `health_check`.
  - `manager.yaml`: the pinned key and its SHA-1 exception.
  - `tests/unit/test_openpgp.py`, `test_openpgp_vectors.py` and `pgpcraft.py`, for coverage, not as a source of truth.
- Out of scope: `platforms.py` and the read-only protection, the launchers, the command line, and the macOS and Windows paths.

## Method

- Standards: RFC 4880 sections 5.2, 6 and 7; RFC 9580 where it differs; FIPS 186-4 section 4.7.
- Environment: Ubuntu on flow, Linux 7.0.0, Python 3.12.3. The reviewer did not run gpg itself; the unit suite compared every vector with gpg 2.4.4.
- Tests run: `python3 -m unittest discover -s tests/unit`, 69 tests, 2 skipped.
- Adversarial checks, in two scripts of about 70 lines each, kept only in the session's scratchpad and not in this repository:
  - rclone's real v1.76.0 `SHA256SUMS`, changed in 24 ways: line endings, trailing whitespace, dash-escaping, armor headers, text before and after, joined messages, `Hash:` header variants, non-ASCII characters, control characters, a clock before the signature, input over 1 MiB, and the exception missing or misspelt.
  - Signatures made with the test suite's DSA key: a lone CR and a file separator inside a signed line, SHA-1 without the exception, SHA-256 with the SHA-1 exception, and SHA-224 with an exception naming `sha224`.
  - DSA values out of range or altered: r or s of 0, r or s plus q, r of q, s replaced by q − s, and SHA-512 truncated to q's length.
  - Degenerate keys: g of 1, y of 1, y of p − 1, q not dividing p − 1, and g not of order q.
  - 20,000 random byte mutations, alternately of a signature packet and of the key block.
  - A signature packet with a 65,535-bit MPI, timed.

## The security claims

| Claim | Answer | Evidence |
| :-- | :-- | :-- |
| No `SHA256SUMS` line or asset hash is accepted unless the pinned key signed it | Yes, with F1 | Every changed form of the real file was refused or returned the same 4,553 characters. The returned text is a fixed function of the hashed bytes, and signed lines hold no LF, so they read back one way only. F1 is the exception: a control character in a signed line, which needs the key's signature |
| SHA-1 is accepted only under the manifest's exception, and only for the pinned key | Yes | SHA-1 was refused with no exception, and with the exception spelt `SHA1`. The exception is compared exactly and read from the pinned key's entry in `manager.yaml` |
| DSA and RSA verification are correct: key checks, value ranges, hash truncation | Yes for DSA; RSA from the unit vectors only | Genuine DSA signatures were accepted, including SHA-512 truncated; every out-of-range or altered value was refused; every degenerate key was refused |
| Every malformed or oversized input fails with `SignatureError`, quickly | Yes | No other exception escaped the 20,000 mutations, and none was accepted. A 65,535-bit MPI was refused in about 10 ms; input over 1 MiB is refused before parsing |
| `manager.py` extracts, cross-checks and restores only from verified bytes and verified text | Yes | `extract` takes the one named member from the bytes that were hashed. An asset listed twice is refused. GitHub's digest is compared after the signature check, and a missing or non-SHA-256 digest is refused. A restore verifies the archived bytes it then installs |

## Findings

| ID | Severity | Location | Finding | Reproducer | Suggested fix | Resolution |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| F1 | Low | `openpgp.py:381,420,423`; `manager.py:144-146` | A signed line may hold a lone CR, VT, FF or a file, group or record separator. gpg hashes it as one line; `splitlines()` and `split()` in `verify_files` treat it as a line break or whitespace | Clearsign `<64 a>  safe.zip\r<64 b>  rclone-v1.76.0-linux-amd64.zip` with the test DSA key: it verifies, and `verify_files` takes `bbbb…` as the asset's hash. `\x1c` gives the same | Refuse control characters other than tab in signed lines, and split the signed text on LF only | Fixed in `a00481b`: both changes, with tests for eight control characters and for the reproducer |
| F2 | Note | `openpgp.py:118` | A base64 line beginning with `=` would be taken for the armor checksum, and the armor refused | Reasoning; gpg's 64-character lines never produce it | None needed: it fails closed | Accepted |
| F3 | Note | `openpgp.py:365` | `_guarded` does not catch `KeyError`, `ZeroDivisionError` or `RecursionError` | No path that raises them was found | Catch them if a path appears | Accepted |
| F4 | Note | `openpgp.py:316` | The expiry comparison accepts a signature in the second it expires | Reasoning | None needed | Accepted |
| F5 | Note | `manager.py:180-181` | An archived asset without its `SHA256SUMS` raised `FileNotFoundError` rather than a `ManagerError`. It still refused to install | Remove the archived `SHA256SUMS` and install that version | Raise a `ManagerError` naming the folder | Fixed in `a00481b`, with a test |
| F6 | Note | `manager.yaml` | `signature: "required"` and `digest: "required"` are never read; the code always enforces both, so the settings suggest they could be turned off | Reading the code | Say so in the file | Fixed in `a00481b`: a comment says both checks are always enforced |

## Deviations from the standards

All are stricter than the standards, and each fails closed. rclone's real file passes all of them.

- The `Hash:` header is required and must name the signature's hash. RFC 9580 section 7 makes it optional, so a release made without the header would be refused.
- The hash must be at least as long as q. FIPS 186-4 allows the leftmost bits of a shorter hash.
- A signed line beginning with `-` but not `- ` is refused.
- MPIs must be in canonical form, the issuer must be named in the hashed area, the unhashed area may hold only issuer subpackets, and a clearsigned message must carry a text signature, type 0x01.

## Accepted risks

- rclone signs with DSA-1024 over SHA-1, about 80-bit security; FIPS 186-4 allows 1024-bit DSA only for checking old signatures. A SHA-1 collision attack would need rclone to sign text an attacker chose, while `SHA256SUMS` holds SHA-256 values and names that rclone controls. The required GitHub digest is a second, independent check for every download. The reviewer advised keeping the exception as narrow as it is: exactly `sha1`, read from the pinned key's entry.
- The latest version comes from GitHub's API over TLS. A compromised API could offer an older release that rclone did sign. The version is checked against a pattern and is part of the asset name, so a `SHA256SUMS` from another version cannot match.

## Not checked

- Whether p and q are prime, and whether the key's sizes are a pair FIPS 186-4 allows. Acceptable because the key is pinned by fingerprint.
- Key expiry, revocation and the signature's time against the key's creation. The pinned key's self-signatures carry no expiry; revocation needs a network check.
- A live comparison with gpg; the review relied on the suite's gpg-checked vectors.
- Future rclone releases, and the macOS and Windows code paths.

## Verdict

Fit for a 0.1.0 release. The reviewer advised fixing F1 first, as a small hardening change, and treating the rest as notes.

## Maintainer's response

Recorded by the authoring session.

- F1, F5 and F6 are fixed in `a00481b`. The unit suite there runs 73 tests, 2 skipped.
- F2, F3 and F4 are accepted: each fails closed or is negligible.
- A correction: the report said two gpg comparisons were skipped. At `1f0c836` the two skipped tests were the wheel test, which needs `OSAT_INSTALL_TESTS=1`, and a Windows-only launcher test. The gpg comparisons ran.
- An addition: the report does not give the outcome of the SHA-256 and SHA-224 checks. Run again at `a00481b`: SHA-256 with the SHA-1 exception is accepted, as SHA-256 is without it; SHA-224 is refused with any exception, since the verifier supports only SHA-1, SHA-256, SHA-384 and SHA-512; SHA-1 with an exception naming `sha224` is refused. The exception adds SHA-1 and nothing else.
- A correction: the report credits `check_key` with refusing each degenerate key. The adversarial script signed for those keys with r and s of 1, so it shows each was refused, but not which check refused it. `check_key` covers all five cases by its code, `openpgp.py:433-443` at `a00481b`.
- This review does not meet the requirement for a review by a person or a model other than Claude Opus 5.5, which stays open before the 0.1.0 tag. The reviewer may share the author's blind spots.

## License

This document, *Review of openpgp.py by Claude Opus 5.5*, by **Christopher Steel**, with AI assistance from **Claude Opus 5.5 (Anthropic)**, is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).

![CC License](https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/by.svg)

## Changelog

| Version | Date       | Change |
| :------ | :--------- | :----- |
| 0.1.0   | 2026-12-05 | First version |
