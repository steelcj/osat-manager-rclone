# osat-manager-rclone

`manage-rclone` installs [rclone](https://rclone.org/) into your own account, without root. It keeps several versions side by side, switches between them, and keeps every verified download so a version can be restored without a network. It succeeds the installer in osat-fluent-rclone-tool.

Every download is verified twice before it is unpacked: against rclone's clearsigned `SHA256SUMS`, signed with the key pinned in `manager.yaml`, and against the SHA-256 digest GitHub reports for the asset. See [decision 0001](lang/en/docs/decisions/0001--build-manage-rclone-v0-1-0.md).

## Status

In development, towards 0.1.0. Not yet usable. The plan is in the [kickoff](lang/en/docs/sessions/2026-12-05--15-35-06-opus-5.5-osat-manager-rclone-manager-plan-and-kickoff.md).

## Layout

| Path | What it holds |
| :-- | :-- |
| `VERSION` | The repository's version |
| `CHANGELOG.md` | What changed in each release |
| `ROADMAP.md` | Planned and possible work |
| `CONTRIBUTORS.md` | How changes, versions and releases are handled |
| `CLAUDE.md` | The rules an AI collaborator follows here |
| `scripts/` | The release scripts |
| `lang/en/docs/decisions/` | Decision records |
| `lang/en/docs/sessions/` | Plans, kickoffs and session reports |
| `lang/en/docs/automa/` | The standing rules for documents |
| `lang/en/docs/guides/` | Step-by-step guides |

## Releases

Releases are cut and published with the scripts in `scripts/`, as described in [Cut and Publish a Release](lang/en/docs/guides/releases/cut-and-publish-a-release.md).

## License

Code is licensed GPL-3.0-or-later, and documentation CC BY 4.0, as [`REUSE.toml`](REUSE.toml) records. See [LICENSE](LICENSE) and [LICENSES/](LICENSES/).
