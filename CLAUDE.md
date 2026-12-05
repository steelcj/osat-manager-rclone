<!-- fairy:begin claude-md-signpost -->
# CLAUDE.md

This repository governs its documents with standing rules, called automa. An automa is followed exactly, every time, by whoever picks it up, human or AI.

Read this before starting any work.

## Rules in force

- Every directive in `lang/en/docs/automa/ai-collaboration/defaults/` applies to this session.
- Every markdown rule in `lang/en/docs/automa/markdown/defaults/` applies to everything you write here.
- License sections come from the templates in `lang/en/docs/automa/licenses/`.

## Style guides

- Style guides are defined in the uc-wisdom repository, under `lang/en/docs/technical/markdown/guides/` (https://github.com/steelcj/uc-wisdom). Add your uc-wisdom checkout to the session with `/add-dir` before writing documents, and treat it as read-only.
- `style-guide--versioned-documents-in-unrendered-markdown` governs structure, filenames, frontmatter and closing sections. The register guides, such as `style-guide--technical-documentation-for-technologists`, govern voice and audience.
- If uc-wisdom is not available in the session, stop and ask before writing a document.
- Every document names its governing guide on the `Style Guide:` line in its version block.
- Follow the guide the document names. When editing, the document's declared guide wins.
- When creating a new document, ask which register applies, technical or plain language, and record the choice on the `Style Guide:` line.

## Attribution

- Record AI assistance in `dc:contributor` using the form "Name (Organization)".
- Transcribe what is true. Never invent it. Leave the field out entirely when no AI helped.

## Versioning

- New documents start at version 0.1.0 with Status: Draft.
- Every change gets a changelog entry.

## If this file and a rule disagree

The rule document wins. This file is a signpost, not the law. If it points the wrong way, fix this file.
<!-- fairy:end claude-md-signpost -->

## Design

Code in this repository is designed by The Unix Way and keeps it simple, as uc-wisdom describes in `lang/en/docs/technical/the-unix-way.md`, `do-one-thing-well.md` and `make-it-work-make-it-right-make-it-fast.md`. Reuse before writing, change only what the tool forces, and add nothing the current version does not need.

Take nothing from uc-automa or uc-portage.
