# Roadmap

## Next

- Test Linux arm64 end to end.
- Test macOS and Windows end to end, and mark each platform's status in `manager.yaml` when it passes.
- Ask rclone to sign `SHA256SUMS` with its existing RSA 4096 key, `E3B3 58DC 858F B307 F481 70B9 CB0D BEBC 5F32 C81D`, listed in https://rclone.org/KEYS. When releases carry that signature, pin the RSA key and remove the SHA-1 exception.
- An independent review of `lib/osat_manager_rclone/openpgp.py` by someone who did not write it, before the 0.1.0 tag.

## If needed

- Other rclone builds: Linux 386, ARM32 and MIPS, the BSDs, Solaris, Plan 9 and Windows arm64.
- A shared manager package with osat-manager-restic, since the two differ only in their verifier and `manager.yaml`.
- A command to drop a version from the verified archive, which only `--uninstall` empties in 0.1.0.
- Keep GitHub's digest in the archive, so that an offline restore can check it again.
- Check rclone's published key list, https://rclone.org/KEYS, for a revocation of the pinned key, raised by the reviews of `openpgp.py`.
- Adopt a manually installed rclone in place, rather than asking the user to move it aside.
