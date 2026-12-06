"""The manager contract, offline, against signed fake releases in a
sandbox: user-space install, versions side by side, switching, aliases,
renaming, protection, the verified archive, self-install and uninstall."""

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from support import REPO, ManagerError, Sandbox, fake_runner, test_manifest

from osat_manager_rclone.manifest import load_manifest

POSIX = os.name != "nt"
ROOT = POSIX and os.geteuid() == 0


class Install(Sandbox):

    def test_latest_is_installed_and_active(self):
        self.assertEqual(self.manager.install(), "1.76.0")
        self.assertEqual(self.manager.read_state()["active"], "1.76.0")
        self.assertTrue(self.paths.binary("1.76.0").is_file())
        self.assertIn("now active", self.messages[-1])

    def test_a_latest_older_than_the_newest_installed_is_refused(self):
        self.manager.install("1.76.0")
        self.net.latest_version = lambda api_url: "1.75.2"
        with self.assertRaises(ManagerError) as caught:
            self.manager.install()
        self.assertIn("older than 1.76.0", str(caught.exception))
        self.assertIn("--install 1.75.2", str(caught.exception))
        self.assertEqual(self.manager.installed(), ["1.76.0"])
        self.manager.install("1.75.2")          # named, it is the user's choice
        self.assertEqual(self.manager.installed(), ["1.75.2", "1.76.0"])

    def test_a_damaged_state_file_is_reported_plainly(self):
        self.manager.install("1.76.0")
        for text in ("{bad", "[]"):
            with self.subTest(text=text):
                self.paths.state.write_text(text, encoding="utf-8")
                with self.assertRaises(ManagerError) as caught:
                    self.manager.read_state()
                self.assertIn("is damaged", str(caught.exception))

    def test_two_versions_side_by_side_and_switching(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.assertEqual(self.manager.installed(), ["1.75.2", "1.76.0"])
        self.manager.switch("1.75.2")
        state = self.manager.read_state()
        self.assertEqual(state["active"], "1.75.2")
        self.assertIn(str(self.paths.binary("1.75.2")),
                      self.paths.launcher("rclone").read_text())
        self.assertIn(str(self.paths.binary("1.76.0")),
                      self.paths.launcher("rclone-1.76").read_text())

    def test_provenance_records_the_verification(self):
        self.manager.install("1.76.0")
        text = (self.paths.versions / "1.76.0" / "provenance.json").read_text()
        self.assertIn('"signed_by": "', text)
        self.assertIn('"github_digest": "', text)
        self.assertIn("rclone-v1.76.0-linux-amd64.zip", text)

    def test_a_version_never_published_says_so(self):
        with self.assertRaises(ManagerError) as caught:
            self.manager.install("1.99.0")
        self.assertIn("never published", str(caught.exception))

    def test_a_tampered_download_is_refused_and_nothing_is_kept(self):
        self.net.tamper = "linux-amd64.zip"
        with self.assertRaises(ManagerError) as caught:
            self.manager.install("1.76.0")
        self.assertIn("does not match the signed", str(caught.exception))
        self.assertEqual(self.manager.installed(), [])
        self.assertEqual(self.manager.archived(), [])

    def test_a_signature_from_another_key_is_refused(self):
        manifest = test_manifest()
        manifest["verification"]["signing_key"] = \
            load_manifest(REPO / "manager.yaml")["verification"]["signing_key"]
        manager = self.make_manager(manifest)
        with self.assertRaises(ManagerError):
            manager.install("1.76.0")
        self.assertEqual(manager.installed(), [])

    def test_a_binary_reporting_another_version_is_not_installed(self):
        manager = self.make_manager(runner=lambda argv: "rclone v0.1.0\n")
        with self.assertRaises(ManagerError) as caught:
            manager.install("1.76.0")
        self.assertIn("not installed", str(caught.exception))
        self.assertEqual(manager.installed(), [])


    def test_the_health_check_gives_rclone_a_config_file_that_never_exists(self):
        calls = []

        def runner(argv):
            calls.append(argv)
            return fake_runner(argv)
        self.make_manager(runner=runner).install("1.76.0")
        self.assertEqual(calls[0][1:3], ["version", "--config"])
        config = Path(calls[0][3])
        self.assertEqual(config.parent, Path(calls[0][0]).parent)
        self.assertFalse(config.exists())
        self.assertFalse(self.paths.staging.exists())

    def test_a_github_digest_that_disagrees_is_refused(self):
        self.net.digests["rclone-v1.76.0-linux-amd64.zip"] = "sha256:" + "0" * 64
        with self.assertRaises(ManagerError) as caught:
            self.manager.install("1.76.0")
        self.assertIn("GitHub reports SHA-256", str(caught.exception))
        self.assertEqual(self.manager.installed(), [])
        self.assertEqual(self.manager.archived(), [])

    def test_a_missing_github_digest_is_refused(self):
        self.net.digests["rclone-v1.76.0-linux-amd64.zip"] = None
        with self.assertRaises(ManagerError) as caught:
            self.manager.install("1.76.0")
        self.assertIn("no SHA-256 digest", str(caught.exception))
        self.assertEqual(self.manager.installed(), [])

    def test_sha1_is_refused_without_the_exception(self):
        manifest = test_manifest()
        del manifest["verification"]["signing_key"]["signature_hash_exception"]
        manager = self.make_manager(manifest)
        with self.assertRaises(ManagerError) as caught:
            manager.install("1.76.0")
        self.assertIn("SHA1 is accepted only", str(caught.exception))
        self.assertEqual(manager.installed(), [])

    def test_a_zip_without_the_named_binary_is_refused(self):
        manifest = test_manifest()
        manifest["sources"]["binary"]["linux"] = "rclone-v{version}/rclone"
        manager = self.make_manager(manifest)
        with self.assertRaises(ManagerError) as caught:
            manager.install("1.76.0")
        self.assertIn("does not hold exactly one file", str(caught.exception))
        self.assertEqual(manager.installed(), [])

    def test_an_asset_listed_twice_in_the_signed_sums_is_refused(self):
        from pgpcraft import Spec, clearsign, load_key
        name = "rclone-v1.76.0-linux-amd64.zip"
        line = f"{'0' * 64}  {name}"
        sums = clearsign([line, line], Spec(load_key("dsa1024"), hash_alg=2))
        with self.assertRaises(ManagerError) as caught:
            self.manager.verify_files(sums.encode(), name, b"")
        self.assertIn("more than once", str(caught.exception))


    def test_a_signed_line_with_a_lone_cr_is_not_read_as_two(self):
        from pgpcraft import Spec, clearsign, load_key
        name = "rclone-v1.76.0-linux-amd64.zip"
        line = f"{'a' * 64}  safe.zip\r{'b' * 64}  {name}"
        sums = clearsign([line], Spec(load_key("dsa1024"), hash_alg=2))
        with self.assertRaises(ManagerError) as caught:
            self.manager.verify_files(sums.encode(), name, b"")
        self.assertIn("control character", str(caught.exception))


class Archive(Sandbox):

    def test_restore_from_the_archive_with_the_network_off(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.remove("1.75.2")
        self.assertEqual(self.manager.installed(), ["1.76.0"])
        self.assertIn("1.75.2", self.manager.archived())
        self.net.online = False
        before = len(self.net.requests)
        self.manager.install("1.75.2")
        self.assertEqual(len(self.net.requests), before,
                         "no network request was made")
        self.assertIn("1.75.2", self.manager.installed())
        self.assertTrue(any("re-checked" in m for m in self.messages))

    def test_an_archive_missing_its_sums_is_refused_plainly(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.remove("1.75.2")
        folder = self.manager.paths.archive / "1.75.2"
        os.chmod(folder, 0o755)
        (folder / "SHA256SUMS").unlink()
        self.net.online = False
        with self.assertRaises(ManagerError) as caught:
            self.manager.install("1.75.2")
        self.assertIn("not its SHA256SUMS", str(caught.exception))
        self.assertNotIn("1.75.2", self.manager.installed())

    def restore_with_no_network(self, resolver_error):
        """Restore from the archive with the real network class, while
        name resolution and connections are patched to record each call
        and raise. Returns the recorded calls."""
        import socket
        from unittest import mock
        from osat_manager_rclone.net import Network
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.remove("1.75.2")
        calls = []

        def getaddrinfo(*args, **kwargs):
            calls.append(("getaddrinfo", args))
            raise resolver_error

        def create_connection(*args, **kwargs):
            calls.append(("create_connection", args))
            raise OSError("no network in this test")

        real_network = self.make_manager()
        real_network.net = Network(timeout=2)
        # rclone's real HTTPS URLs, so any attempt would reach the sockets.
        real_network.manifest["sources"] = \
            load_manifest(REPO / "manager.yaml")["sources"]
        with mock.patch.object(socket, "getaddrinfo", getaddrinfo), \
                mock.patch.object(socket, "create_connection", create_connection):
            real_network.install("1.75.2")
        self.assertIn("1.75.2", real_network.installed())
        return calls

    def test_an_offline_restore_makes_no_network_attempt(self):
        calls = self.restore_with_no_network(OSError("refused in this test"))
        self.assertEqual(calls, [], "the restore tried the network")

    def test_an_offline_restore_works_when_names_do_not_resolve(self):
        import socket
        calls = self.restore_with_no_network(
            socket.gaierror(socket.EAI_NONAME, "Name or service not known"))
        self.assertEqual(calls, [], "the restore tried the network")

    def test_the_patches_do_catch_a_network_attempt(self):
        """The control: with nothing archived, the same patches see the
        download attempt, so the two tests above can fail."""
        import socket
        from unittest import mock
        from osat_manager_rclone.net import Network
        calls = []

        def getaddrinfo(*args, **kwargs):
            calls.append(("getaddrinfo", args))
            raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")

        manager = self.make_manager()
        manager.net = Network(timeout=2)
        manager.manifest["sources"] = load_manifest(REPO / "manager.yaml")["sources"]
        with mock.patch.object(socket, "getaddrinfo", getaddrinfo), \
                mock.patch("osat_manager_rclone.net.time.sleep"):
            with self.assertRaises(ManagerError):
                manager.install("1.75.2")
        self.assertTrue(calls, "a download attempt went unnoticed")

    def test_a_tampered_archive_is_refused(self):
        from osat_manager_rclone.platforms import unprotect
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.remove("1.75.2")
        asset = self.paths.archive / "1.75.2" / "rclone-v1.75.2-linux-amd64.zip"
        unprotect(asset.parent)
        asset.write_bytes(asset.read_bytes() + b"x")
        self.net.online = False
        with self.assertRaises(ManagerError):
            self.manager.install("1.75.2")

    def test_the_active_version_cannot_be_removed(self):
        self.manager.install("1.76.0")
        with self.assertRaises(ManagerError):
            self.manager.remove("1.76.0")


class Aliases(Sandbox):

    def test_rename_an_alias(self):
        self.manager.install("1.76.0")
        self.manager.rename_alias("rclone-1.76=r76")
        self.assertFalse(self.paths.launcher("rclone-1.76").exists())
        self.assertTrue(self.paths.launcher("r76").is_file())
        self.assertTrue(self.paths.launcher("rclone").is_file())
        self.manager.install("1.75.2")
        self.assertTrue(self.paths.launcher("r76").is_file(),
                        "a renamed alias keeps its name across switches")

    def test_a_launcher_not_written_by_the_manager_is_left_alone(self):
        self.paths.bin_dir.mkdir(parents=True)
        self.paths.launcher("rclone").write_text("#!/bin/sh\necho mine\n")
        with self.assertRaises(ManagerError):
            self.manager.install("1.76.0")
        self.assertIn("mine", self.paths.launcher("rclone").read_text())

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_both_alias_forms_resolve(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.rename_alias("rclone-1.75=r75")
        for name, version in (("rclone", "1.76.0"), ("r75", "1.75.2")):
            out = subprocess.run([str(self.paths.launcher(name)), "version"],
                                 capture_output=True, text=True).stdout
            self.assertIn(f"rclone v{version}", out)


class ManagerReviewFindings(Sandbox):
    """Fixes for the manager findings of GPT-6.2's review of 0361ba4, in
    lang/en/docs/reviews/; the IDs are the review's."""

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_f15_a_path_with_an_apostrophe_is_quoted(self):
        from osat_manager_rclone.platforms import Paths
        self.paths = Paths(self.tmp / "it's here", self.tmp / "bin", False)
        self.manager = self.make_manager()
        self.manager.install("1.76.0")
        launcher = str(self.paths.launcher("rclone"))
        self.assertEqual(subprocess.run(["sh", "-n", launcher]).returncode, 0)
        out = subprocess.run([launcher, "version"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("rclone v1.76.0", out.stdout)
        out = subprocess.run([launcher, "selfupdate"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertIn("selfupdate is disabled", out.stderr)

    def test_f23_a_trailing_newline_is_not_a_version_or_an_alias(self):
        from osat_manager_rclone.manager import version_key
        with self.assertRaises(ManagerError):
            version_key("1.76.0\n")
        self.manager.install("1.75.2")
        with self.assertRaises(ManagerError):
            self.manager.rename_alias("rclone-1.75=r75\n")
        self.assertFalse(self.paths.launcher("r75\n").exists())

    @unittest.skipUnless(POSIX, "makes a symlink")
    def test_f17_protection_never_changes_what_a_symlink_points_to(self):
        from osat_manager_rclone.platforms import protect, unprotect
        outside = self.tmp / "outside"
        outside.write_text("mine")
        outside.chmod(0o640)
        tree = self.tmp / "tree"
        tree.mkdir()
        (tree / "link").symlink_to(outside)
        protect(tree)
        self.assertEqual(outside.stat().st_mode & 0o777, 0o640)
        unprotect(tree)
        self.assertEqual(outside.stat().st_mode & 0o777, 0o640)

    def test_f25_a_failed_write_leaves_the_old_file_and_no_partial(self):
        from unittest import mock
        from osat_manager_rclone.manager import write_whole
        target = self.tmp / "SHA256SUMS"
        target.write_bytes(b"old")
        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                write_whole(target, b"new")
        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["SHA256SUMS"])
        write_whole(target, b"new")
        self.assertEqual(target.read_bytes(), b"new")

    @unittest.skipUnless(POSIX, "makes a symlink")
    def test_f17_a_symlink_at_a_launcher_path_is_never_followed(self):
        outside = self.tmp / "outside"
        self.paths.bin_dir.mkdir(parents=True)
        for target in (outside, Path(os.devnull)):
            with self.subTest(target=str(target)):
                link = self.paths.launcher("rclone")
                if link.is_symlink():
                    link.unlink()
                link.symlink_to(target)
                with self.assertRaises(ManagerError) as caught:
                    self.manager.install("1.76.0")
                self.assertIn("not written by manage-rclone", str(caught.exception))
                self.assertTrue(link.is_symlink())
                self.assertFalse(outside.exists())


class SelfUpdate(Sandbox):

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_the_rclone_launchers_refuse_selfupdate(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        for name in ("rclone", "rclone-1.75"):
            for args in (["selfupdate"], ["-v", "selfupdate", "--beta"],
                         ["--config", "x.conf", "selfupdate"]):
                with self.subTest(launcher=name, args=args):
                    out = subprocess.run([str(self.paths.launcher(name)), *args],
                                         capture_output=True, text=True)
                    self.assertEqual(out.returncode, 1)
                    self.assertEqual(out.stdout, "", "rclone itself ran")
                    self.assertIn("selfupdate is disabled", out.stderr)
                    self.assertIn("manage-rclone --install", out.stderr)

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_other_commands_still_reach_rclone(self):
        self.manager.install("1.76.0")
        out = subprocess.run([str(self.paths.launcher("rclone")), "version"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("rclone v1.76.0", out.stdout)

    def test_the_manager_launcher_is_not_guarded(self):
        self.manager.self_install(REPO / "manager.yaml")
        self.assertNotIn("selfupdate",
                         self.paths.launcher("manage-rclone").read_text())

    def test_without_the_manifest_entry_nothing_is_refused(self):
        manifest = test_manifest()
        del manifest["tool"]["refuse_subcommand"]
        self.make_manager(manifest).install("1.76.0")
        self.assertNotIn("selfupdate", self.paths.launcher("rclone").read_text())


class Protection(Sandbox):

    @unittest.skipIf(ROOT, "root ignores file permissions")
    def test_an_installed_version_cannot_be_modified(self):
        self.manager.install("1.76.0")
        binary = self.paths.binary("1.76.0")
        with self.assertRaises(PermissionError):
            with binary.open("ab") as f:
                f.write(b"x")
        if POSIX:
            with self.assertRaises(PermissionError):
                (binary.parent / "extra").write_text("x")


class SelfInstallAndUninstall(Sandbox):

    def test_uninstall_leaves_nothing_behind(self):
        self.manager.install("1.75.2")
        self.manager.install("1.76.0")
        self.manager.self_install(REPO / "manager.yaml")
        (self.paths.bin_dir / "someone-elses-tool").write_text("x\n")
        self.manager.uninstall()
        self.assertFalse(self.paths.root.exists())
        self.assertEqual([p.name for p in self.paths.bin_dir.iterdir()],
                         ["someone-elses-tool"])

    def test_a_created_directory_holding_anything_else_is_kept(self):
        self.manager.install("1.76.0")
        (self.paths.bin_dir / "someone-elses-tool").write_text("x\n")
        self.manager.uninstall()
        self.assertTrue((self.paths.bin_dir / "someone-elses-tool").is_file())
        self.assertFalse(self.paths.root.exists())

    def test_a_directory_that_existed_before_is_kept_even_if_empty(self):
        self.paths.bin_dir.mkdir(parents=True)
        self.manager.install("1.76.0")
        self.manager.uninstall()
        self.assertTrue(self.paths.bin_dir.is_dir())

    def test_directories_the_manager_created_are_removed_when_empty(self):
        self.manager.install("1.76.0")
        self.manager.uninstall()
        self.assertFalse(self.paths.bin_dir.exists())
        self.assertEqual(list(self.tmp.iterdir()), [])

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_the_self_installed_manager_runs_from_anywhere(self):
        self.manager.self_install(REPO / "manager.yaml")
        out = subprocess.run([str(self.paths.launcher("manage-rclone")),
                              "--version"], cwd=str(self.tmp),
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("manage-rclone", out.stdout)

    @unittest.skipUnless(POSIX, "runs the launcher with /bin/sh")
    def test_the_manager_uninstalls_itself_through_its_launcher(self):
        uninstall_through_launcher(self)


def uninstall_through_launcher(case):
    """Run the self-installed manager's own launcher, which uninstall
    deletes while it runs: an error passes its exit code through, and
    uninstall succeeds cleanly."""
    case.manager.install("1.76.0")
    case.manager.self_install(REPO / "manager.yaml")
    env = dict(os.environ, OSAT_RCLONE_HOME=str(case.paths.root),
               OSAT_BIN_DIR=str(case.paths.bin_dir))
    launcher = str(case.paths.launcher("manage-rclone"))
    failed = subprocess.run([launcher, "--switch", "9.9.9"], cwd=str(case.tmp),
                            env=env, capture_output=True, text=True)
    case.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
    case.assertIn("[manage-rclone ERROR]", failed.stderr)
    out = subprocess.run([launcher, "--uninstall", "--yes"], cwd=str(case.tmp),
                         env=env, capture_output=True, text=True)
    case.assertEqual((out.returncode, out.stderr), (0, ""), out.stdout)
    case.assertFalse(case.paths.root.exists())
    case.assertFalse(case.paths.bin_dir.exists())


class Bytecode(unittest.TestCase):

    def test_the_manager_writes_no_bytecode_cache(self):
        out = subprocess.run([sys.executable, "-c", "import osat_manager_rclone, sys; "
                              "print(sys.dont_write_bytecode)"],
                             env=dict(os.environ, PYTHONPATH=str(REPO / "lib")),
                             capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "True", out.stderr)


class Windows(Sandbox):
    system = "windows"

    def test_zip_assets_and_cmd_launchers(self):
        self.manager.install("1.76.0")
        self.assertTrue(self.paths.binary("1.76.0").name.endswith(".exe"))
        launcher = self.paths.launcher("rclone")
        self.assertEqual(launcher.suffix, ".cmd")
        text = launcher.read_bytes()
        self.assertIn(b"\r\n", text)
        self.assertTrue(text.endswith(b' %*\r\n'))
        self.assertIn(b"\r\n(goto) 2>nul & \"", text,
                      "the command runs on the line that ends the batch file")

    def test_the_cmd_launcher_refuses_selfupdate(self):
        self.manager.install("1.76.0")
        lines = self.paths.launcher("rclone").read_text().splitlines()
        guard = [l for l in lines if "selfupdate" in l]
        self.assertEqual(len(guard), 1)
        self.assertTrue(guard[0].startswith('for %%a in (%*) do if /i "%%~a"=="selfupdate" ('))
        self.assertTrue(guard[0].endswith(" & exit /b 1)"))
        self.assertLess(lines.index(guard[0]),
                        [i for i, l in enumerate(lines) if l.startswith("(goto)")][0])
        # Each echo is inside the if's parentheses, where cmd would act on
        # any of these characters in the message itself.
        for message in re.findall(r"echo (.*?) 1>&2", guard[0]):
            self.assertFalse(set(message) & set("()<>|^&%"), message)

    def test_a_percent_sign_in_a_path_is_not_expanded(self):
        text = self.manager.launcher_text([r"C:\100%done\rclone.exe"])
        self.assertIn(r'"C:\100%%done\rclone.exe" %*', text)

    @unittest.skipIf(POSIX, "runs the launcher with cmd.exe")
    def test_the_manager_uninstalls_itself_through_its_launcher(self):
        uninstall_through_launcher(self)


if __name__ == "__main__":
    unittest.main()
