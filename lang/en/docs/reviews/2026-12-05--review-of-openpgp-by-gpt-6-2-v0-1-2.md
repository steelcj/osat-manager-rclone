---
title: Review of openpgp.py by GPT-6.2
description: Security review of the supplied openpgp.py snapshot, Git commit unknown, conditionally fit for controlled legacy verification after remediation and integration validation.
version: 0.1.2
status: provisional
path: lang/en/docs/reviews/2026-12-05--review-of-openpgp-by-gpt-6-2-v0-1-2.md
date: 2026-12-05
language: en-CA
---

# Review of openpgp.py by GPT-6.2

Version: 0.1.2
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0-5-0

## Abstract

OpenAI GPT-6.2 reviewed the supplied 514-line `openpgp.py` snapshot for cryptographic correctness, defensive parsing and software supply-chain trust. The Git commit was not supplied; the file is identified by its SHA-256 digest below. No direct signature forgery against a correctly provisioned, valid pinned key was established, but unrestricted production release is not recommended until the identified risks and integration requirements are addressed.

## Reviewer

| Field | Value |
| :-- | :-- |
| Reviewer | OpenAI GPT-6.2; finer build identifier unavailable |
| Relation to the author | AI reviewer; author identity and model not established; independence from development not independently verified |
| Given | Uploaded source, its embedded requirements and review-record template; no repository history, trust manifest or integration code |
| Dates | 2026-12-05, start and completion in America/Toronto |
| Recorded by | GPT-6.2, the reviewer |

## Scope

- Commit: `a00481b9105b3407a056ffdca8bbb7cfee87993e`, added by the maintainer. The snapshot SHA-256 below matches `lib/osat_manager_rclone/openpgp.py` at this commit and no other.
- Reviewed: `openpgp.py`, lines 1–514, including armor, packets, MPIs, key pinning, subpackets, RSA and DSA verification, and clearsigned text handling.
- Snapshot SHA-256: `b44663748a60e53e421e224871555e2b52b51106f9019119eb81de1b600d2182`.
- Out of scope: `manager.py`, `manager.yaml`, `.errors`, trusted key provisioning, release selection, downloads, checksum parsing, extraction, restoration and installation. These were not supplied. Repository-relative source path is unknown; positions below use the uploaded filename.

## Method

- Standards: [RFC 4880](https://www.rfc-editor.org/rfc/rfc4880.html), sections 3.2, 4.2, 5.2, 5.5, 6, 7 and 12.2; [RFC 9580](https://www.rfc-editor.org/rfc/rfc9580.html), sections 5.2, 5.5, 7 and 12 (OpenPGP packet, cleartext and algorithm policies); [RFC 8017](https://www.rfc-editor.org/rfc/rfc8017.html), sections 8.2 and 9.2 (RSA PKCS#1 v1.5); [FIPS 186-4](https://doi.org/10.6028/NIST.FIPS.186-4), section 4.7 (DSA verification); [FIPS 186-5](https://doi.org/10.6028/NIST.FIPS.186-5) (legacy DSA policy). These are reference points, not a certification or exhaustive conformance review.
- Environment: Linux sandbox, Python 3.13.5. The missing `.errors.ManagerError` was replaced with a minimal exception stub for isolated checks. GnuPG was not used in the confirmed checks.
- Tests run: `sha256sum /mnt/data/openpgp.py`, `wc -l /mnt/data/openpgp.py`, and an inline `python -` script loading the uploaded module with the exception stub. The script confirmed permissive armor boundaries, missing armor separator, NaN clock acceptance, exact-expiration acceptance, trailing whitespace and terminal bare CR acceptance.
- Adversarial checks: deterministic random parser smoke test using `random.Random(42)`, 10,000 byte strings of lengths 0–255, each passed to `list(packets(data))` and `subpackets(data)`. Of 20,000 invocations, 19,870 raised `SignatureError`, 130 were structurally accepted, and none raised an unexpected exception. Structural acceptance is not signature acceptance. The inline test script was not retained as a repository artifact. This is not coverage-guided fuzzing.
- Evidence qualification: the earlier narrative review reported four independently generated signature scenarios and a different random-test tally. No executable script or tool record substantiating those earlier figures is available here; they are not counted as verified evidence in this record. Full cryptographic known-answer and differential tests remain outstanding.

## The security claims

| Claim | Answer | Evidence |
| :-- | :-- | :-- |
| No `SHA256SUMS` line or asset hash is accepted unless the pinned key signed it | Not determined | `openpgp.py:389–430` rejects substantive unsigned prefix/suffix and returns canonicalized signed text only after verification; `openpgp.py:455–484` enforces key matching and signature verification. Actual asset hash consumption and end-to-end behaviour are unavailable. |
| SHA-1 is accepted only under the manifest's exception, and only for the pinned key | Not determined | `openpgp.py:455–471` requires the supplied fingerprint to match and the exception to equal `sha1`. The manifest is not supplied, and the API does not bind exceptions intrinsically to a particular key. The module-level default rejection is established by inspection. |
| DSA and RSA verification are correct: key checks, value ranges, hash truncation | No | `openpgp.py:487–514` implements full RSA encoding comparison, signature ranges and DSA truncation/equation consistently with the referenced algorithms. However, `openpgp.py:433–443` does not establish DSA primality or valid parameter pairs, nor basic RSA modulus/exponent sanity fully. This is a failure of the complete key-validation claim, not a demonstrated forgery. |
| Every malformed or oversized input fails with `SignatureError`, quickly | No | `openpgp.py:105–116` accepts surrounding text and missing separator; `openpgp.py:381–415` accepts certain noncanonical endings; `openpgp.py:448–477` imposes no detached data limit. Confirmed parser reproducers below; timing bounds not established. |
| `manager.py` extracts, cross-checks and restores only from verified bytes and verified text | Not determined | `manager.py` was not supplied. No integration test was possible. |

## Findings

Severity reflects an executable software supply-chain threat model. High findings are policy/lifecycle risks, not demonstrated signature forgeries. Several require controls in the caller rather than this module. All resolutions remain open pending maintainer decisions; no fixes were made.

| ID | Severity | Location | Finding | Reproducer | Suggested fix | Resolution |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| F1 | high | `openpgp.py:57–68`, `openpgp.py:464–471` | SHA-1 compatibility weakens signature collision resistance and departs from modern OpenPGP policy. | Inspection: exception `sha1` enables hash ID 2; no forgery demonstrated. | Explicit key-specific, time-bounded exception; warning and migration plan. | Accepted |
| F2 | high | `openpgp.py:70–71`, `openpgp.py:439–443` | DSA 1024/160 is permitted, approximately 80-bit classical strength. | Inspect minimum modulus and subgroup lengths; FIPS 186-5 legacy DSA policy. | Restrict legacy DSA to independently verified publisher keys; migrate when upstream permits. | Accepted |
| F3 | high | `openpgp.py:208–235`, `openpgp.py:455–460` | No intrinsic key revocation, expiration or retirement enforcement. | Inspect key packet filtering; revocation and certification packets are ignored. | Trusted external registry with emergency revocation, rotation and retirement. | Accepted for 0.1.0; in the roadmap |
| F4 | high | `openpgp.py:292–335` | Signature validity does not enforce release freshness or prevent rollback. | Inspect time checks: old non-expiring signatures remain eligible. Actual downgrade not tested. | Enforce expected release identity and downgrade policy in caller. | Fixed in `0361ba4` |
| F5 | medium | `openpgp.py:433–443`, `openpgp.py:511` | Incomplete DSA key validation and RSA sanity checks. DSA subgroup order claim is not established without primality. | Inspect absent primality checks, size pair checks, RSA modulus parity and exponent upper bound. | Independently validate pinned key parameters at provisioning; enforce appropriate bounds and parameter pairs. | Fixed in `0361ba4`, as a unit test |
| F6 | medium | `openpgp.py:155–163`, `openpgp.py:433–443`, `openpgp.py:497` | No explicit upper cryptographic operand limits below the MPI format maximum of 65,535 bits. | Inspect 16-bit MPI length and unbounded public exponent; no timing benchmark. Pinning limits remote exploitability. | Bound RSA modulus/exponent and DSA modulus; reject oversized values before expensive arithmetic. | Accepted |
| F7 | medium | `openpgp.py:226–229`, `openpgp.py:455` | SHA-1 v4 fingerprint is the sole key pin. | Inspect fingerprint derivation and candidate selection; no second-preimage attack demonstrated. | Supplement standard fingerprint with independently provisioned SHA-256 pin over defined key material. | Accepted |
| F8 | medium | `openpgp.py:338–357`, `openpgp.py:468–471` | Weak-hash exception is a separate caller argument, not intrinsically bound to trusted publisher policy. | Inspect API and exception comparison; no manifest available. | Use immutable trusted key policy with allowed algorithms, hashes and retirement date. | Accepted |
| F9 | medium | `openpgp.py:448–449`, `openpgp.py:477` | Detached data has no size limit and concatenation duplicates data in memory. | Inspect `data + sig.hashed + trailer`; no memory benchmark. | Incremental hashing; bound manifest size or provide streaming interface. | Accepted |
| F10 | low | `openpgp.py:105–130` | Armor accepts unsigned surrounding text and omitted header separator. | Confirmed: `dearmor('prefix\\n'+a+'\\nsuffix', 'SIGNATURE')` returns `b'a'` for armor `a` containing `YQ==`; removing blank separator also succeeds. Escapes denote newline characters. | Require exact envelope boundaries and header separator; test CRC and base64 strictness. | Fixed in `0361ba4` |
| F11 | low | `openpgp.py:314–317`, `openpgp.py:345–357` | NaN clock bypasses time comparisons; exact expiration accepted. | Confirmed with synthetic metadata: creation 100, expiry interval 10; `now=111` rejected, `110` and `float('nan')` accepted. No signature forgery implied. | Validate finite nonnegative clock; define and enforce exact expiration boundary. | Fixed in `0361ba4` |
| F12 | low | `openpgp.py:381–415` | Clearsigned parser accepts whitespace-only suffix and terminal bare CR despite documented strictness. | Confirmed: append newline, space and tab, or a bare CR to a syntactically valid envelope; `read_clearsigned()` returns signed line `hello`. | Reject lone CR and nonempty suffix lines; document tolerated dash escape variants. | Fixed in `0361ba4` |
| F13 | note | `openpgp.py:55–71`, `openpgp.py:208–223` | Limited algorithm agility; newer key/signature formats and algorithms unsupported. | Inspect supported algorithm IDs and v4 checks. | Preserve narrow scope; plan migration and fail closed on unsupported formats. | Accepted |
| F14 | note | `openpgp.py:360–368` | Universal `SignatureError` guarantee exceeds actual exception contract. | Inspect exception tuple; resource exhaustion and unexpected runtime errors are outside it. | Caller must abort installation on any verifier failure; distinguish operational failures in logs. | Accepted |

## Deviations from the standards

The following restrictions intentionally narrow interoperability. They are acceptable for a controlled publisher profile if documented and tested against actual upstream fixtures.

- `openpgp.py:155–163`, `166–197`: canonical nonzero MPIs, no partial or indeterminate packet lengths, no empty packets. This can reject otherwise representable OpenPGP structures; the narrow profile does not require them.
- `openpgp.py:208–223`, `269–289`: only version 4 RSA/DSA keys and version 4 signatures; exactly one signature packet. Newer formats, multiple signatures and other valid algorithms are unsupported.
- `openpgp.py:292–335`: mandatory hashed issuer fingerprint and creation time, duplicate creation/expiry rejection, and issuer-only unhashed subpackets. Some older or differently structured valid signatures will be rejected. Unknown critical subpackets are rejected, as required for safe interpretation, rather than being a discretionary stricter rule.
- `openpgp.py:371–430`: ASCII-only cleartext, one matching Hash header, strict substantive envelope boundaries and a normalized return representation. Non-ASCII text or other header arrangements can be rejected. The actual whitespace and bare-CR exceptions are findings F10/F12.
- `openpgp.py:433–443`, `464–471`: restricted algorithm and hash set. SHA-1 and DSA legacy acceptance are departures from modern security policy (F1/F2), not stronger restrictions.
- Direct pinning of the signing key instead of evaluating an OpenPGP certificate chain is a different application trust model. Revocation and lifecycle controls must be provided separately (F3).

## Accepted risks

These are reviewer judgements, not maintainer acceptance or authorization to deploy.

- A narrow standard-library-only verifier is reasonable for a small predetermined publisher set if independent cryptographic tests and strict provisioning are maintained. The absence of a third-party runtime library reduces dependencies but does not establish cryptographic assurance.
- Direct signing-subkey pinning without primary-key binding verification is acceptable when the exact subkey is independently authenticated and external trust withdrawal is enforced (`openpgp.py:30–32`, `455–460`).
- A normal byte comparison for RSA verification is acceptable because the inputs and expected encoding are public (`openpgp.py:487–498`).
- Rejection of unsupported algorithms and stricter formatting is preferable to insecure fallback; upstream compatibility must be checked.
- Legacy SHA-1/DSA use may be conditionally tolerated for rclone compatibility only after confirming the actual upstream key and signatures, recording the exception and controlling its retirement. This is not unconditional acceptance of F1/F2.

## Not checked

- Git commit, repository-relative module path, authorship and development history were not provided.
- The style guide named in the template was not supplied; template structure is preserved but full style-guide conformance was not checked.
- Actual rclone signing key, historical release signatures, release-signing algorithm requirements and independently verified supplementary key digest were not established in this record.
- Cryptographic known-answer vectors, independent implementation comparison, exhaustive malformed-input tests, coverage-guided fuzzing, CPU/memory benchmarks and formal verification remain outstanding.
- The real exception class, manifest policy, downloader, checksum parser, release selection, archive extraction, restoration, installation and failure handling were not available.
- Key compromise response, revocation distribution, secure local configuration permissions, and downgrade persistence were not tested.
- No end-to-end demonstration of a published rclone unsigned-checksum injection advisory was performed. The module's boundary protections were assessed by inspection and parser checks only.

## Verdict

Fit once named findings are resolved. Not fit for unrestricted automated production installation on the evidence available.

Before release, address F3/F4/F8 through trusted policy and integration controls; resolve or explicitly constrain F1/F2 with independently confirmed upstream compatibility, documented legacy exception and retirement policy; address F5/F6/F9/F10/F11/F12; add a supplementary key pin or record the rationale for deferring F7. F13/F14 require a documented migration and failure-handling policy. Verify known-answer and differential cryptographic tests and end-to-end manager tests, including consumption of returned authenticated text only and rejection of unauthorized rollback. Record the full reviewed commit and maintainer dispositions. No direct signature forgery against a valid independently provisioned pinned key has been demonstrated; this is not proof of security.

## Maintainer's response

Five findings are fixed, in `0361ba4`, before the 0.1.0 tag; the rest are accepted, for the reasons below. The Resolution column records each decision. The reviewer's evidence script, run against the fixed `openpgp.py`, shows F10, F11 and F12 refused, its baselines still accepted, and the same parser tally.

Facts the reviewer did not have, from the code and `manager.yaml` at the reviewed commit:

- The only caller, `manager.py`, reads the pinned key, its fingerprint and its hash exception from one entry in `manager.yaml`, which ships with the manager. Nothing is fetched to decide trust.
- The pinned key is rclone's primary key, `FBF737ECE9F8AB18604BD2AC93935E02FF3B54FA`, and it signs `SHA256SUMS` directly; no subkey is involved.
- The manager never passes a clock: `now` is always `time.time()`.
- Downloads are capped: `SHA256SUMS` at 1 MiB, an asset at 256 MiB, the release API's answer at 4 MiB. A clearsigned message over 1 MiB is refused before parsing.
- The signature is checked before anything is unpacked, in a staging folder. Any exception, a `SignatureError` or another, stops the install with nothing installed.

Fixed before the tag:

- F4. `--install` with no version refuses a "latest" release older than the newest version installed. An explicit `--install VERSION` stays allowed, since the user chose it.
- F5. A unit test checks that the pinned key's p and q are prime, and that its sizes are 1024 and 160 bits, so a change to the pinned key cannot slip past. A runtime test adds nothing while the key is fixed in the manifest.
- F10. `dearmor` refuses text before or after the armor, and armor without the blank line after its headers.
- F11. A clock that is not a finite number is refused, and a signature expires at its expiry time, not one second after.
- F12. Only empty lines may follow the signature, and a CR is allowed only before LF, including at the end of the message.

Accepted:

- F1 and F2. rclone signs with DSA-1024 over SHA-1, and decision 0001 accepts it for that key only: the exception is part of the pinned key's entry in `manager.yaml`, and `openpgp.py` refuses SHA-1 without it. A dated exception was considered and not adopted, since rclone has not changed its key and a date would break installs for no change in risk. The exception goes when rclone signs with its RSA 4096 key, which `ROADMAP.md` asks for. The required GitHub digest is a second check on every download.
- F3. Trust in the key is withdrawn by a manager release that removes or replaces it in `manager.yaml`. Checking rclone's published key list for a revocation is added to `ROADMAP.md`.
- F6. Signature values are range-checked against the pinned key before any arithmetic: r and s against q, the RSA value against n. The key's own sizes are fixed by the manifest.
- F7. `manager.yaml` holds the whole public key, not only its fingerprint, so the pin is the key material itself. The fingerprint is a consistency check between two fields of that one trusted file: whoever could change the key could change the fingerprint too, so a second, stronger pin in the same file would add nothing.
- F8. The exception and the key come from the same entry in `manager.yaml`, which is the trusted policy.
- F9. rclone publishes a clearsigned `SHA256SUMS`, limited to 1 MiB; detached signatures are kept only for the restic-derived path and are not used for rclone.
- F13. The narrow profile is intended; unsupported formats fail closed.
- F14. The manager stops on any exception, not only `SignatureError`, and installs nothing; see above.

The record's commit was added by the maintainer from the snapshot's SHA-256.

Follow-up answers, given to the maintainer after the review:

- The reviewer withdrew the figures of its earlier narrative review, mentioned under Method, as evidence: four cryptographic signature scenarios, and a parser tally of 19,794 rejections and 206 acceptances. None could be reproduced.
- It reconstructed the parser and time-validation checks as a standalone script and ran it against the reviewed source, with SHA-256 `b44663748a60e53e421e224871555e2b52b51106f9019119eb81de1b600d2182`, on Linux x86-64 with Python 3.13.5. The run reproduced F10, F11 and F12, and exactly reproduced the parser results under Method: 20,000 invocations with seed 42, 19,870 `SignatureError` exceptions, 130 structural acceptances and no unexpected exception. The script is a reconstruction, not the original inline script. It and the reviewer's output are kept in `lang/en/docs/reviews/evidence/2026-12-05--openpgp-gpt-6-2/`. The maintainer ran the script against `openpgp.py` at the reviewed commit, on Linux x86-64 with Python 3.12.3, and its output was identical to the reviewer's but for the Python and platform line.
- It described the parser checks as deterministic randomized smoke testing, not fuzzing. Independent RSA and DSA cryptographic tests remain outstanding in its view.
- It judged its severities conservative, since the caller was not supplied, and named F3, F4, F8 and F9 as findings whose severity could fall once `manager.py` and `manager.yaml` are reviewed. It will give a revised verdict after reviewing them with this response.

## License

This document, *Review of openpgp.py by GPT-6.2*, prepared by **GPT-6.2 (OpenAI)** using Christopher Steel's review record template, is proposed for release under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/), consistent with the supplied template. The maintainer should confirm attribution and licensing before publication.

![CC License](https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/by.svg)

## Changelog

| Version | Date | Change |
| :------ | :--------- | :----- |
| 0.1.2 | 2026-12-05 | F4, F5, F10, F11 and F12 fixed in `0361ba4`; the Resolution column names the commit |
| 0.1.1 | 2026-12-05 | The maintainer's response, with the reviewer's follow-up answers, and the Resolution column filled in |
| 0.1.0 | 2026-12-05 | First review record; static findings and confirmed isolated parser checks; maintainer response pending. The maintainer added the commit and fixed the findings table's separator row |
