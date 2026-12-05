"""The OpenPGP verifier, against rclone's real v1.76.0 clearsigned
SHA256SUMS and the pinned key in manager.yaml."""

import unittest

from support import REPO, zip_member

from osat_manager_rclone.manifest import load_manifest
from osat_manager_rclone.openpgp import (SignatureError, keys,
                                         verify_clearsigned)

SUMS = zip_member("rclone-release-signature.zip", "SHA256SUMS").decode()
KEY = load_manifest(REPO / "manager.yaml")["verification"]["signing_key"]
LINUX = ("b00f00b3266c3764413afe599d3ec316f6f43b3e0ea8a0bc1d186d2133e46df7"
         "  rclone-v1.76.0-linux-amd64.zip")


def check(text, exception="sha1"):
    return verify_clearsigned(text, KEY["public_key"], KEY["fingerprint"],
                              hash_exception=exception)


class RealSignature(unittest.TestCase):

    def test_the_pinned_key_has_the_documented_fingerprint(self):
        self.assertEqual(KEY["fingerprint"],
                         "FBF737ECE9F8AB18604BD2AC93935E02FF3B54FA")
        self.assertIn(KEY["fingerprint"],
                      [k.fingerprint for k in keys(KEY["public_key"])])

    def test_the_manifest_names_the_sha1_exception(self):
        self.assertEqual(KEY["signature_hash_exception"], "sha1")

    def test_rclone_1_76_0_checksums_verify(self):
        signed = check(SUMS)
        self.assertIn(LINUX + "\n", signed)
        self.assertEqual(len(signed.splitlines()), 47)
        self.assertNotIn("PGP", signed)

    def test_without_the_exception_sha1_is_refused(self):
        with self.assertRaises(SignatureError) as caught:
            check(SUMS, exception=None)
        self.assertIn("SHA1 is accepted only", str(caught.exception))

    def test_an_exception_for_another_hash_does_not_allow_sha1(self):
        with self.assertRaises(SignatureError):
            check(SUMS, exception="md5")

    def test_a_changed_checksum_is_refused(self):
        with self.assertRaises(SignatureError):
            check(SUMS.replace("b00f00b3", "b00f00b4", 1))

    def test_a_changed_signature_value_is_refused(self):
        lines = SUMS.splitlines()
        i = lines.index("-----END PGP SIGNATURE-----") - 2
        line = lines[i]
        lines[i] = line[:-2] + ("AA" if line[-2:] != "AA" else "BB")
        with self.assertRaises(SignatureError):
            check("\n".join(lines) + "\n")

    def test_another_pinned_fingerprint_is_refused(self):
        with self.assertRaises(SignatureError):
            verify_clearsigned(SUMS, KEY["public_key"], "00" * 20,
                               hash_exception="sha1")

    def test_unsigned_text_after_the_signature_is_refused(self):
        with self.assertRaises(SignatureError) as caught:
            check(SUMS + "0" * 64 + "  rclone-v1.76.0-linux-amd64.zip\n")
        self.assertIn("after the signature", str(caught.exception))

    def test_unsigned_text_before_the_message_is_refused(self):
        with self.assertRaises(SignatureError):
            check("0" * 64 + "  rclone-v1.76.0-linux-amd64.zip\n" + SUMS)

    def test_a_wrong_hash_header_is_refused(self):
        with self.assertRaises(SignatureError) as caught:
            check(SUMS.replace("Hash: SHA1", "Hash: SHA256", 1))
        self.assertIn("Hash header", str(caught.exception))

    def test_crlf_line_endings_verify(self):
        self.assertIn(LINUX, check(SUMS.replace("\n", "\r\n")))


if __name__ == "__main__":
    unittest.main()
