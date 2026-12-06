# Roadmap

## Next

- Test Linux arm64 end to end.
- Test macOS and Windows end to end, and mark each platform's status in `manager.yaml` when it passes.
- Ask rclone to sign `SHA256SUMS` with its existing RSA 4096 key, `E3B3 58DC 858F B307 F481 70B9 CB0D BEBC 5F32 C81D`, listed in https://rclone.org/KEYS. When releases carry that signature, pin the RSA key and remove the SHA-1 exception.
- A security review of the supporting modules, `manifest.py`, `net.py` and `platforms.py`, which the reviews of `openpgp.py` and `manager.py` did not cover.

## If needed

- Other rclone builds: Linux 386, ARM32 and MIPS, the BSDs, Solaris, Plan 9 and Windows arm64.
- A shared manager package with osat-manager-restic, since the two differ only in their verifier and `manager.yaml`.
- A command to drop a version from the verified archive, which only `--uninstall` empties in 0.1.0.
- Remove the last installed version and keep the manager. `--remove` refuses the active version, and a single version is always active, so today only `--uninstall` removes it, together with the manager, the archive and every launcher. Removing it would also remove the `rclone` launcher and leave no version active. osat-manager-restic has the same refusal.
- Keep GitHub's digest in the archive, so that an offline restore can check it again.
- Check rclone's published key list, https://rclone.org/KEYS, for a revocation of the pinned key, raised by the reviews of `openpgp.py`.
- A lock, so that two runs of the manager at once cannot interleave their changes; raised as F19 by GPT-6.2's review of the manager.
- Self-install that stages the new copy before replacing the old, so an interrupted self-install leaves the old manager working; raised as F22 by the same review.
- A test of the Windows launchers' argument handling with cmd metacharacters, with the Windows end-to-end run; raised as F16 by the same review.
- Adopt a manually installed rclone in place, rather than asking the user to move it aside.
- Signed releases of manage-rclone. 0.1.0 is unsigned, and releases are unsigned by default. Signing needs a signing subkey on the maintainer's key, which can only certify and encrypt today, and the public key published with its fingerprint in `SECURITY.md` and the usage guide. Then publish with `scripts/publish-release.py --sign`, and the usage guide's optional signature check applies.
