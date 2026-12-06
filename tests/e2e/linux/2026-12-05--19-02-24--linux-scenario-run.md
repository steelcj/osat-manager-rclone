# Linux end-to-end scenario run

Result: passed

Started 2026-12-06T00:02:25Z, finished 2026-12-06T00:03:11Z, in the Incus container osat-rclone-deb13, restored to its clean snapshot before and after the run.

```text
Instance: osat-rclone-deb13, restored to snapshot 'clean'
Image: Debian GNU/Linux 13 (trixie), base image 82dd585181f0
Python: Python 3.13.5, user tester (uid 1500), not root
Commit: b4ef1c8
== snapshot
PASS  recorded 3 entries in the clean account
== install-manager
[manage-rclone] installed manage-rclone 0.0.0 into /home/tester/.local/share/osat/rclone/manager

PASS  the manager installs itself
  $ /home/tester/.local/bin/manage-rclone --version
    manage-rclone 0.0.0
PASS  manage-rclone runs from its launcher
== install-two
  $ /home/tester/.local/bin/manage-rclone --install 1.75.2
    [manage-rclone] installed rclone 1.75.2, verified against the signed SHA256SUMS and GitHub's digest
    [manage-rclone] rclone 1.75.2 is now active
  $ /home/tester/.local/bin/manage-rclone --install
    [manage-rclone] latest rclone release: 1.76.0
    [manage-rclone] installed rclone 1.76.0, verified against the signed SHA256SUMS and GitHub's digest
    [manage-rclone] rclone 1.76.0 is now active
  $ /home/tester/.local/bin/manage-rclone --status
    manage-rclone 0.0.0
    install root  /home/tester/.local/share/osat/rclone
    aliases in    /home/tester/.local/bin
    active        1.76.0
    installed     1.75.2, 1.76.0
    archived      1.75.2, 1.76.0
    alias         rclone-1.75  (1.75)
    alias         rclone-1.76  (1.76)
    alias         rclone  (default)
    alias         manage-rclone  (self)
PASS  1.75.2 and 1.76.0 are installed side by side
PASS  provenance records GitHub's digest, equal to the signed SHA-256
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.76.0
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.27.3
    - go/linking: static
    - go/tags: none
PASS  the generic alias runs the latest, 1.76.0
== switch
  $ /home/tester/.local/bin/manage-rclone --switch 1.75.2
    [manage-rclone] rclone 1.75.2 is now active
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.75.2
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.26.9
    - go/linking: static
    - go/tags: none
PASS  switched to 1.75.2
  $ /home/tester/.local/bin/manage-rclone --switch 1.76.0
    [manage-rclone] rclone 1.76.0 is now active
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.76.0
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.27.3
    - go/linking: static
    - go/tags: none
PASS  switched back to 1.76.0
== rename-alias
  $ /home/tester/.local/bin/manage-rclone --alias rclone-1.75=r75
    [manage-rclone] alias rclone-1.75 is now r75
  $ /home/tester/.local/bin/r75 version --config /tmp/e2e-rclone.conf
    rclone v1.75.2
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.26.9
    - go/linking: static
    - go/tags: none
PASS  the renamed alias r75 runs {OLDER}
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.76.0
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.27.3
    - go/linking: static
    - go/tags: none
PASS  the generic alias still runs {NEWER}
PASS  the old alias name is gone
== protection
PASS  an installed binary cannot be modified
PASS  an installed binary cannot be deleted
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.76.0
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.27.3
    - go/linking: static
    - go/tags: none
PASS  rclone still runs
  $ /home/tester/.local/bin/rclone selfupdate
    manage-rclone: selfupdate is disabled for rclone installed by manage-rclone.
    Use manage-rclone --install for the latest verified release, or manage-rclone --install VERSION.
PASS  rclone selfupdate is refused by the launcher, pointing to the manager
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.76.0
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.27.3
    - go/linking: static
    - go/tags: none
PASS  rclone is unchanged
== remove
  $ /home/tester/.local/bin/manage-rclone --remove 1.75.2
    [manage-rclone] removed rclone 1.75.2; its verified archive is kept
  $ /home/tester/.local/bin/manage-rclone --status
    manage-rclone 0.0.0
    install root  /home/tester/.local/share/osat/rclone
    aliases in    /home/tester/.local/bin
    active        1.76.0
    installed     1.76.0
    archived      1.75.2, 1.76.0
    alias         rclone-1.76  (1.76)
    alias         rclone  (default)
    alias         manage-rclone  (self)
PASS  1.75.2 is removed
PASS  1.75.2 is still in the verified archive
== restore-offline
PASS  the network is disconnected
  $ /home/tester/.local/bin/manage-rclone --install 1.75.2
    [manage-rclone] restoring rclone-v1.75.2-linux-amd64.zip from the verified archive, signature and checksum re-checked
    [manage-rclone] installed rclone 1.75.2, verified against the signed SHA256SUMS
    [manage-rclone] rclone 1.75.2 is now active
PASS  1.75.2 is restored from the archive
  $ /home/tester/.local/bin/manage-rclone --switch 1.75.2
    [manage-rclone] rclone 1.75.2 is now active
  $ /home/tester/.local/bin/rclone version --config /tmp/e2e-rclone.conf
    rclone v1.75.2
    - os/version: debian 13.8 (64 bit)
    - os/kernel: 7.0.0-43-generic (x86_64)
    - os/type: linux
    - os/arch: amd64
    - go/version: go1.26.9
    - go/linking: static
    - go/tags: none
PASS  the restored 1.75.2 runs
== uninstall
  $ /home/tester/.local/bin/manage-rclone --uninstall --yes
    [manage-rclone] removed /home/tester/.local/share/osat/rclone and every launcher manage-rclone wrote; rclone's own configuration and remotes are untouched
PASS  the install root is gone
PASS  no launcher is left
== compare
PASS  the account is exactly as it was before the manager
```
