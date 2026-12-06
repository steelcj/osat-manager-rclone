---
title: Review Record Template
description: The template for recording a security review of code in osat-manager-rclone, so that every review states who reviewed which commit, how, what was found, what was not checked, and what the maintainer did about each finding.
version: 0.1.0
status: provisional
path: lang/en/docs/reviews/review-record-template-v0-1-0.md
date: 2026-12-05
language: en-CA
---

# Review Record Template

Version: 0.1.0
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0-5-0

## Abstract

A review's verdict means little without its scope, method and limits. This template asks for them. Copy it once for each review into `lang/en/docs/reviews/YYYY-MM-DD--review-of-<subject>-by-<reviewer>-v0-1-0.md`, using the date the review finished, and fill in every section. A section that does not apply says so and why; none is left out. The record holds for the commit it names, and a later change to the reviewed files needs a review of that change.

## How to use this template

- Replace each instruction in brackets with what was found.
- Write the reviewer's own conclusions in the sections from Reviewer to Verdict. The maintainer writes only in Maintainer's response, and in the Resolution column of the findings.
- Cite evidence for every answer: a test, a reproducer, a line of code, or a standard. "Checked, no issue" needs saying how.
- Quote file positions as `path:line` at the reviewed commit.

## The template

````markdown
---
title: Review of <subject> by <reviewer>
description: <One sentence: what was reviewed, at which commit, and the verdict.>
version: 0.1.0
status: provisional
path: lang/en/docs/reviews/<filename>
date: <YYYY-MM-DD>
language: en-CA
---

# Review of <subject> by <reviewer>

Version: 0.1.0
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0-5-0

## Abstract

[Two or three sentences: who reviewed what, at which commit, and the verdict.]

## Reviewer

| Field | Value |
| :-- | :-- |
| Reviewer | [Name, or the model and its exact version] |
| Relation to the author | [None, colleague, same model as the author, or the author] |
| Given | [What the reviewer was given: code and requirements only, or the design history too] |
| Dates | [When the review started and finished] |
| Recorded by | [Who wrote this record, if not the reviewer] |

## Scope

- Commit: [the full 40-character hash]
- Reviewed: [files, with what in each]
- Out of scope: [what was deliberately left out]

## Method

- Standards: [RFC 4880, RFC 9580, FIPS 186-4, and the sections used]
- Environment: [operating system, Python version, gpg version if used]
- Tests run: [the commands, and their results]
- Adversarial checks: [crafted inputs, fuzzing, and where the scripts are kept]

## The security claims

Answer each with Yes, No or Not determined, and the evidence.

| Claim | Answer | Evidence |
| :-- | :-- | :-- |
| No `SHA256SUMS` line or asset hash is accepted unless the pinned key signed it | | |
| SHA-1 is accepted only under the manifest's exception, and only for the pinned key | | |
| DSA and RSA verification are correct: key checks, value ranges, hash truncation | | |
| Every malformed or oversized input fails with `SignatureError`, quickly | | |
| `manager.py` extracts, cross-checks and restores only from verified bytes and verified text | | |

## Findings

Severity is critical, high, medium, low or note.

| ID | Severity | Location | Finding | Reproducer | Suggested fix | Resolution |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| F1 | | | | | | [Fixed in <commit>, accepted with a reason, or open] |

## Deviations from the standards

[Each place the code is stricter than the standard, and what it could cost. A place where the code is looser than the standard is a finding.]

## Accepted risks

[Risks the reviewer judges acceptable, with the reasoning.]

## Not checked

[What the review did not cover, and why.]

## Verdict

[Fit for release, not fit, or fit once named findings are resolved.]

## Maintainer's response

[The maintainer's decision on each finding and note, and the commits that carry it.]

## License

This document, *Review of <subject> by <reviewer>*, by **<author>**, is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).

![CC License](https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/by.svg)

## Changelog

| Version | Date       | Change |
| :------ | :--------- | :----- |
| 0.1.0   | <YYYY-MM-DD> | First version |
````

## License

This document, *Review Record Template*, by **Christopher Steel**, with AI assistance from **Claude Opus 5.5 (Anthropic)**, is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).

![CC License](https://mirrors.creativecommons.org/presskit/buttons/88x31/svg/by.svg)

## Changelog

| Version | Date       | Change |
| :------ | :--------- | :----- |
| 0.1.0   | 2026-12-05 | First version |
