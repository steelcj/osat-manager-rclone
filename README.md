# osat-manager-rclone

`manage-rclone` installs [rclone](https://rclone.org/) into your own account, without root. It keeps several versions side by side, switches between them, and keeps every verified download so a version can be restored without a network. It succeeds the installer in osat-fluent-rclone-tool.

Every download is verified twice before it is unpacked: against rclone's clearsigned `SHA256SUMS`, signed with the key pinned in `manager.yaml`, and against the SHA-256 digest GitHub reports for the asset. See [decision 0001](lang/en/docs/decisions/0001--build-manage-rclone-v0-1-2.md).

## Status

Version 0.1.2 is released, unsigned; check it against `SHA256SUMS`. Linux on amd64 passes the offline unit suite and the end-to-end scenario; the other platforms are listed in `manager.yaml` but not yet tested.

| Platform | Status |
| :-- | :-- |
| Linux amd64 | Tested end to end in a Debian 13 Incus container, see `tests/e2e/linux/` |
| Linux arm64 | Not yet tested |
| macOS amd64, arm64 | Not yet tested |
| Windows amd64 | Launchers covered by unit tests, not yet tested end to end |

## Quick start

```bash
PYTHONPATH=lib python3 -m osat_manager_rclone --self-install
manage-rclone --install
rclone version
```

If rclone was installed by hand at `~/.local/bin/rclone`, move it aside first. Update with `manage-rclone --install`, never `rclone selfupdate`, which the launchers refuse. [Using manage-rclone](lang/en/docs/guides/usage/using-manage-rclone-v0-1-7.md) covers each command, and why.

## Tests

```bash
python3 -m unittest discover -s tests/unit
tests/e2e/linux/run-incus.sh osat-rclone-deb13
```

The unit suite runs offline. The end-to-end run needs an Incus container with a snapshot named `clean`, holding `python3` and a user `tester` (uid 1500); the [kickoff](lang/en/docs/sessions/2026-12-05--15-35-06-opus-5.5-osat-manager-rclone-manager-plan-and-kickoff.md) shows how to make one.

## Layout

| Path | What it holds |
| :-- | :-- |
| `VERSION` | The repository's version |
| `CHANGELOG.md` | What changed in each release |
| `ROADMAP.md` | Planned and possible work |
| `SECURITY.md` | What happens if rclone's signing key is withdrawn |
| `CONTRIBUTORS.md` | How changes, versions and releases are handled |
| `CLAUDE.md` | The rules an AI collaborator follows here |
| `manager.yaml` | What is installed, from where, and how it is verified |
| `lib/osat_manager_rclone/` | The manager |
| `tests/` | The offline unit suite and the end-to-end scenario |
| `scripts/` | The release scripts |
| `lang/en/docs/decisions/` | Decision records |
| `lang/en/docs/sessions/` | Plans, kickoffs and session reports |
| `lang/en/docs/reviews/` | Security review records, and their template |
| `lang/en/docs/automa/` | The standing rules for documents |
| `lang/en/docs/guides/` | Usage and release guides |

## Releases

Releases are cut and published with the scripts in `scripts/`, as described in [Cut and Publish a Release](lang/en/docs/guides/releases/cut-and-publish-a-release.md).

## License

Code is licensed GPL-3.0-or-later, and documentation CC BY 4.0, as [`REUSE.toml`](REUSE.toml) records. See [LICENSE](LICENSE) and [LICENSES/](LICENSES/).
