"""Test vectors for the OpenPGP verifier.

Every vector records two expected verdicts: the verifier's, and gpg's.
The signatures are crafted by hand (pgpcraft.py), so gpg is the
independent check that each vector is what it claims to be: a vector
meant to be valid except for one property must verify in gpg wherever
gpg does not enforce that property. The verifier may differ from gpg
only where POLICY names the rule that makes it stricter; any other
disagreement, or gpg giving a verdict other than the recorded one,
fails the tests.

rclone's real v1.76.0 clearsigned SHA256SUMS is a vector too, so the
strict rules can never start rejecting a genuine release.
"""

import os
import random
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

import support  # noqa: F401

from pgpcraft import (CREATED, Spec, armor, clearsign, created, issuer_fpr,
                      issuer_id, key_block, load_key, packet, sign,
                      signature_body, sub)
from support import REPO, zip_member

from osat_manager_rclone.manifest import load_manifest
from osat_manager_rclone.openpgp import (SignatureError, keys, verify,
                                         verify_clearsigned)

DATA = b"0123abcd  rclone-v1.76.0-linux-amd64.zip\n"
KEY = load_key("rsa2048")
OTHER = load_key("other2048")
SMALL = load_key("rsa1024")
BLOCK = key_block(KEY)
SUBKEY_BLOCK = key_block(KEY, subkey=OTHER)
NOW = CREATED + 3600
GPG = shutil.which("gpg")
RCLONE_KEY = load_manifest(REPO / "manager.yaml")["verification"]["signing_key"]
DSA_KEY = load_key("dsa1024")
DSA_OTHER = load_key("otherdsa1024")
DSA_BIG = load_key("dsa2048")
DSA_SMALL = load_key("dsa512")
DSA_BLOCK = key_block(DSA_KEY)
LINES = ["0123abcd  rclone-v1.76.0-linux-amd64.zip",
         "4567ef01  rclone-v1.76.0-windows-amd64.zip"]

# Rules under which the verifier is deliberately stricter than gpg.
POLICY = {
    "hash": "SHA-256, SHA-384 and SHA-512, and SHA-1 only where the pinned key's "
            "exception names it; gpg also accepts SHA-1 and SHA-224",
    "prefix": "the 16-bit hash prefix must match; gpg treats it as a hint",
    "issuer": "the hashed area must name the pinned fingerprint, and every issuer "
              "named must be the pinned key; gpg finds the key by any issuer",
    "unhashed": "the unhashed area, which nothing signs, may hold only issuer "
                "subpackets naming the pinned key; gpg ignores what it does not use",
    "subkey": "pinning a subkey's own fingerprint is the trust decision; gpg "
              "requires a binding signature from the primary key",
    "range": "the signature value must be below n, as RFC 8017 requires; gpg "
             "reduces it modulo n",
    "time": "a signature dated in the future is refused; gpg warns and verifies",
    "strict": "a signature block holds one canonically encoded signature packet "
              "and nothing else, in PGP SIGNATURE armor, with each time "
              "subpacket at most once; gpg is lenient",
    "binary": "a signature must be of the type expected: binary (0x00) for a "
              "detached signature, canonical text (0x01) for a clearsigned "
              "message; gpg accepts either",
    "dsa": "a DSA key needs p of at least 1024 bits; gpg accepts smaller",
    "clearsign": "a clearsigned message is correctly dash-escaped, carries "
                 "exactly one Hash header naming the signature's hash and "
                 "exactly one signature, and nothing outside its armor but "
                 "line endings; gpg is lenient",
}


@dataclass
class Vector:
    name: str
    signature: Union[str, bytes]
    ours: str                      # "accept", or a phrase the refusal contains
    gpg: Optional[bool]            # gpg's verdict; None when gpg cannot be asked
    policy: str = ""               # a POLICY key, when ours and gpg differ
    data: bytes = DATA
    block: str = BLOCK
    fingerprint: str = KEY.fingerprint
    now: Optional[float] = NOW
    hash_exception: Optional[str] = None
    clearsigned: bool = False      # signature is a whole clearsigned message


def garbage_after_hash(k, t):
    return (b"\x00\x01" + b"\xff" * 8 + b"\x00" + t).ljust(k, b"\x00")


def short_padding(k, t):
    pad = k - len(t) - 3
    return b"\x00\x01" + b"\xff" * (pad - 9) + b"\x00" + b"\x01" * 8 + t


def block_type_two(k, t):
    return b"\x00\x02" + b"\xff" * (k - len(t) - 3) + b"\x00" + t


SHA512_PREFIX = bytes.fromhex("3051300d060960864801650304020305000440")
GOOD = signature_body(DATA, Spec(KEY))
GOOD_ARMOR = armor(packet(2, GOOD))
HASHED = created() + issuer_fpr(KEY)


def no_crc(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("=")) + "\n"


def vectors():
    v = [
        # Genuine and well formed
        Vector("valid, SHA-256", sign(DATA, Spec(KEY)), "accept", True),
        Vector("valid, SHA-384", sign(DATA, Spec(KEY, hash_alg=9)), "accept", True),
        Vector("valid, SHA-512", sign(DATA, Spec(KEY, hash_alg=10)), "accept", True),
        Vector("valid, no armor checksum", no_crc(sign(DATA, Spec(KEY))), "accept", True),
        Vector("changed data", sign(DATA, Spec(KEY)), "does not match", False,
               data=DATA + b"x"),
        # Property 1: exact padding
        Vector("garbage after the hash", sign(DATA, Spec(KEY, encode=garbage_after_hash)),
               "does not match", False),
        Vector("short padding, garbage in front", sign(DATA, Spec(KEY, encode=short_padding)),
               "does not match", False),
        Vector("block type 2", sign(DATA, Spec(KEY, encode=block_type_two)),
               "does not match", False),
        Vector("DigestInfo for another hash", sign(DATA, Spec(KEY, prefix=SHA512_PREFIX)),
               "does not match", False),
        Vector("value not below n", sign(DATA, Spec(KEY, value=lambda s, n: s + n)),
               "out of range", True, policy="range"),
        Vector("1024-bit key", sign(DATA, Spec(SMALL)), "not a sound RSA key", True,
               block=key_block(SMALL), fingerprint=SMALL.fingerprint,
               policy="hash"),
        # Property 2: issuer
        Vector("no issuer", sign(DATA, Spec(KEY, hashed=created(), unhashed=b"")),
               "issuer", None),
        Vector("issuer only unhashed",
               sign(DATA, Spec(KEY, hashed=created(), unhashed=issuer_fpr(KEY))),
               "hashed area", False),
        Vector("second, conflicting issuer",
               sign(DATA, Spec(KEY, hashed=HASHED + issuer_fpr(OTHER))),
               "not the pinned", True, policy="issuer"),
        Vector("conflicting unhashed key ID",
               sign(DATA, Spec(KEY, unhashed=issuer_id(OTHER))),
               "key ID", True, policy="issuer"),
        Vector("issuer fingerprint of version 5 beside it",
               sign(DATA, Spec(KEY, hashed=HASHED + issuer_fpr(KEY, version=5))),
               "not the pinned", True, policy="issuer"),
        Vector("unknown critical subpacket",
               sign(DATA, Spec(KEY, hashed=HASHED + sub(100, b"x", critical=True))),
               "critical", False),
        Vector("expired", sign(DATA, Spec(KEY, hashed=HASHED + sub(3, (60).to_bytes(4, "big")))),
               "expired", False),
        Vector("made in the future",
               sign(DATA, Spec(KEY, hashed=created(CREATED + 400 * 86400) + issuer_fpr(KEY))),
               "future", True, policy="time"),
        Vector("unknown subpacket in the unhashed area",
               sign(DATA, Spec(KEY, unhashed=issuer_id(KEY) + sub(66, b"x"))),
               "unhashed area", True, policy="unhashed"),
        Vector("text signature, type 0x01", sign(DATA, Spec(KEY, sig_type=1)),
               "not the expected", True, policy="binary"),
        Vector("duplicate creation times",
               sign(DATA, Spec(KEY, hashed=created() + created(CREATED - 60) + issuer_fpr(KEY))),
               "more than one creation time", True, policy="strict"),
        Vector("critical issuer fingerprint",
               sign(DATA, Spec(KEY, hashed=created() + sub(33, b"\x04" + KEY.fpr_bytes, critical=True))),
               "accept", True),
        Vector("hashed issuer key ID without a fingerprint",
               sign(DATA, Spec(KEY, hashed=created() + issuer_id(KEY), unhashed=b"")),
               "hashed area", True, policy="issuer"),
        Vector("expiration of zero, meaning never",
               sign(DATA, Spec(KEY, hashed=HASHED + sub(3, (0).to_bytes(4, "big")))),
               "accept", True),
        Vector("signature algorithm 3 against an algorithm 1 key",
               sign(DATA, Spec(KEY, sig_alg=3)), "algorithm", True, policy="strict"),
        Vector("signature value with a leading zero byte",
               sign(DATA, Spec(KEY, leading_zeros=1)), "non-canonical", True,
               policy="strict"),
        # Property 3: hashes
        Vector("MD5", sign(DATA, Spec(KEY, hash_alg=1)), "not accepted", False),
        Vector("SHA-1", sign(DATA, Spec(KEY, hash_alg=2)), "accepted only", True,
               policy="hash"),
        Vector("SHA-1, with the exception", sign(DATA, Spec(KEY, hash_alg=2)),
               "accept", True, hash_exception="sha1"),
        Vector("MD5, with an exception naming it", sign(DATA, Spec(KEY, hash_alg=1)),
               "not accepted", False, hash_exception="md5"),
        Vector("SHA-224", sign(DATA, Spec(KEY, hash_alg=11)), "not accepted", True,
               policy="hash"),
        # Property 4: hash prefix
        Vector("wrong hash prefix", sign(DATA, Spec(KEY, left16=b"\x00\x00")),
               "does not match", True, policy="prefix"),
        # A different key
        Vector("another key, naming itself",
               sign(DATA, Spec(OTHER, hashed=created() + issuer_fpr(OTHER),
                               unhashed=issuer_id(OTHER))),
               "not the pinned", False),
        Vector("another key, naming the pinned key",
               sign(DATA, Spec(OTHER, hashed=HASHED, unhashed=issuer_id(KEY))),
               "does not match", False),
        # Subkeys: pin the key that actually signs
        Vector("pinned subkey signs", sign(DATA, Spec(OTHER, hashed=created() + issuer_fpr(OTHER),
                                                      unhashed=b"")),
               "accept", False, policy="subkey",
               block=SUBKEY_BLOCK, fingerprint=OTHER.fingerprint),
        Vector("subkey signs, primary pinned",
               sign(DATA, Spec(OTHER, hashed=created() + issuer_fpr(OTHER), unhashed=b"")),
               "not the pinned", False, block=SUBKEY_BLOCK),
    ]
    # Property 5: malformed and truncated input
    malformed = [
        ("header only", armor(b"\xc2")),
        ("two-octet length cut short", armor(b"\xc2\xc5")),
        ("five-octet length cut short", armor(b"\xc2\xff\x00\x00")),
        ("zero-length packet", armor(b"\xc2\x00")),
        ("old format, length missing", armor(b"\x88")),
        ("old format, length cut short", armor(b"\x89\x00")),
        ("old format, indeterminate length", armor(b"\x8b" + GOOD)),
        ("partial length", armor(b"\xc2\xe0" + GOOD)),
        ("version byte only", armor(packet(2, b"\x04"))),
        ("version 3", armor(packet(2, b"\x03" + GOOD[1:]))),
        ("version 5", armor(packet(2, b"\x05" + GOOD[1:]))),
        ("length runs past the end", armor(packet(2, GOOD)[:-5])),
        ("valid, then a stray header", armor(packet(2, GOOD) + b"\xc2")),
        ("valid, then a marker packet", armor(packet(2, GOOD) + packet(10, b"PGP"))),
        ("two signatures", armor(packet(2, GOOD) * 2)),
        ("trailing bytes after the value", armor(packet(2, GOOD + b"\x00"))),
        ("MPI bit count too large",
         armor(packet(2, GOOD[:-258] + (2049).to_bytes(2, "big") + GOOD[-256:]))),
        ("empty subpacket",
         armor(packet(2, signature_body(DATA, Spec(KEY, hashed=b"\x00" + HASHED))))),
        ("subpacket length cut short",
         armor(packet(2, signature_body(DATA, Spec(KEY, hashed=HASHED + b"\xff\x00"))))),
        ("message armor", armor(packet(2, GOOD), "MESSAGE")),
        ("public key armor", armor(packet(2, GOOD), "PUBLIC KEY BLOCK")),
        ("not armored", "not armored at all"),
        ("bad base64 character", GOOD_ARMOR.replace("\n\n", "\n\n!", 1)),
        ("short armor checksum", GOOD_ARMOR.replace("\n=", "\n=AB\n#", 1)),
    ]
    lenient = {"valid, then a marker packet", "two signatures",
               "trailing bytes after the value", "empty subpacket",
               "message armor", "public key armor"}
    v += [Vector(f"malformed: {name}", sig, "", name in lenient,
                 policy="strict" if name in lenient else "")
          for name, sig in malformed]
    v += dsa_vectors() + clearsigned_vectors()
    v += [
        Vector("malformed: non-ASCII", GOOD_ARMOR.replace("\n\n", "\n\né", 1), "", None),
        Vector("malformed: bytes, not text", GOOD_ARMOR.encode(), "", None),
    ]
    return v


def dsa_vectors():
    """Detached DSA signatures, the algorithm rclone signs with."""
    dsa = dict(block=DSA_BLOCK, fingerprint=DSA_KEY.fingerprint)
    sha1 = dict(dsa, hash_exception="sha1")
    big = dict(block=key_block(DSA_BIG), fingerprint=DSA_BIG.fingerprint)
    return [
        Vector("DSA, SHA-256", sign(DATA, Spec(DSA_KEY)), "accept", True, **dsa),
        Vector("DSA, SHA-1 with the exception", sign(DATA, Spec(DSA_KEY, hash_alg=2)),
               "accept", True, **sha1),
        Vector("DSA, SHA-1 without the exception",
               sign(DATA, Spec(DSA_KEY, hash_alg=2)), "accepted only", True,
               policy="hash", **dsa),
        Vector("DSA, SHA-512 truncated to q", sign(DATA, Spec(DSA_KEY, hash_alg=10)),
               "accept", True, **dsa),
        Vector("DSA 2048/256, SHA-256", sign(DATA, Spec(DSA_BIG)), "accept", True, **big),
        Vector("DSA 2048/256, SHA-1 is shorter than q",
               sign(DATA, Spec(DSA_BIG, hash_alg=2)), "shorter than", False,
               hash_exception="sha1", **big),
        Vector("DSA, changed data", sign(DATA, Spec(DSA_KEY)), "does not match",
               False, data=DATA + b"x", **dsa),
        Vector("DSA, r of zero", sign(DATA, Spec(DSA_KEY, value=lambda rs, q: (0, rs[1]))),
               "", False, **dsa),
        Vector("DSA, s not below q",
               sign(DATA, Spec(DSA_KEY, value=lambda rs, q: (rs[0], rs[1] + q))),
               "out of range", False, **dsa),
        Vector("DSA, r and s swapped",
               sign(DATA, Spec(DSA_KEY, value=lambda rs, q: (rs[1], rs[0]))),
               "does not match", False, **dsa),
        Vector("DSA, another key naming the pinned key",
               sign(DATA, Spec(DSA_OTHER, hashed=created() + issuer_fpr(DSA_KEY),
                               unhashed=issuer_id(DSA_KEY))),
               "does not match", False, **dsa),
        Vector("DSA, 512-bit key", sign(DATA, Spec(DSA_SMALL)), "not a sound DSA key",
               True, policy="dsa", block=key_block(DSA_SMALL),
               fingerprint=DSA_SMALL.fingerprint),
        Vector("DSA signature against an RSA key", sign(DATA, Spec(DSA_KEY,
               hashed=created() + issuer_fpr(KEY), unhashed=issuer_id(KEY))),
               "algorithm", False),
    ]


def clearsigned_vectors():
    """Whole clearsigned messages, as rclone publishes SHA256SUMS."""
    sums = zip_member("rclone-release-signature.zip", "SHA256SUMS").decode()
    real = dict(block=RCLONE_KEY["public_key"],
                fingerprint=RCLONE_KEY["fingerprint"], now=None,
                hash_exception="sha1", clearsigned=True)
    ours = dict(block=DSA_BLOCK, fingerprint=DSA_KEY.fingerprint,
                hash_exception="sha1", clearsigned=True)
    good = clearsign(LINES, Spec(DSA_KEY, hash_alg=2))
    dashed = ["-- a line that begins with a dash", *LINES]
    spaced = [LINES[0] + "  \t", LINES[1]]
    return [
        Vector("rclone v1.76.0, real", sums, "accept", True, **real),
        Vector("rclone v1.76.0, changed checksum",
               sums.replace("b00f00b3", "b00f00b4", 1), "does not match", False, **real),
        Vector("rclone v1.76.0, without the exception", sums, "accepted only", True,
               policy="hash", **dict(real, hash_exception=None)),
        Vector("clearsigned, SHA-1", good, "accept", True, **ours),
        Vector("clearsigned, SHA-256", clearsign(LINES, Spec(DSA_KEY)), "accept",
               True, **ours),
        Vector("clearsigned, dash-escaped line",
               clearsign(dashed, Spec(DSA_KEY, hash_alg=2)), "accept", True, **ours),
        Vector("clearsigned, a dashed line left unescaped",
               clearsign(dashed, Spec(DSA_KEY, hash_alg=2)).replace(
                   "\n- --", "\n--", 1), "not dash-escaped", True, policy="clearsign", **ours),
        Vector("clearsigned, trailing whitespace, which is not signed",
               clearsign(spaced, Spec(DSA_KEY, hash_alg=2)), "accept", True, **ours),
        Vector("clearsigned, changed line", good.replace("0123abcd", "0123abce", 1),
               "does not match", False, **ours),
        Vector("clearsigned, line added", good.replace(
                   LINES[1], LINES[1] + "\n89ab  evil.zip", 1),
               "does not match", False, **ours),
        Vector("clearsigned, text after the signature", good + "89ab  evil.zip\n",
               "after the signature", True, policy="clearsign", **ours),
        Vector("clearsigned, text before the message", "89ab  evil.zip\n" + good,
               "must begin with", True, policy="clearsign", **ours),
        Vector("clearsigned, Hash header naming another hash",
               clearsign(LINES, Spec(DSA_KEY, hash_alg=2), header="Hash: SHA256"),
               "Hash header", False, **ours),
        Vector("clearsigned, two hashes in the header",
               clearsign(LINES, Spec(DSA_KEY, hash_alg=2), header="Hash: SHA1,SHA256"),
               "Hash header", True, policy="clearsign", **ours),
        Vector("clearsigned, no Hash header",
               clearsign(LINES, Spec(DSA_KEY, hash_alg=2), header=""),
               "Hash header", True, policy="clearsign", **ours),
        Vector("clearsigned, another armor header",
               clearsign(LINES, Spec(DSA_KEY, hash_alg=2),
                         header="Hash: SHA1\nComment: hello"),
               "unexpected armor header", False, **ours),
        Vector("clearsigned, binary signature type",
               good.replace(good[good.index("-----BEGIN PGP SIGNATURE"):],
                            sign("\r\n".join(LINES).encode(),
                                 Spec(DSA_KEY, hash_alg=2))),
               "not the expected", True, policy="binary", **ours),
        Vector("clearsigned, two signature blocks",
               good + good[good.index("-----BEGIN PGP SIGNATURE"):],
               "exactly one armored signature", True, policy="clearsign", **ours),
    ]


def ours_accepts(vector):
    try:
        if vector.clearsigned:
            verify_clearsigned(vector.signature, vector.block,
                               vector.fingerprint, now=vector.now,
                               hash_exception=vector.hash_exception)
        else:
            verify(vector.data, vector.signature, vector.block,
                   vector.fingerprint, now=vector.now,
                   hash_exception=vector.hash_exception)
        return True, ""
    except SignatureError as exc:
        return False, str(exc)


class Verdicts(unittest.TestCase):
    """The verifier's verdict on every vector."""

    def test_every_vector(self):
        for vector in vectors():
            with self.subTest(vector=vector.name):
                accepted, message = ours_accepts(vector)
                if vector.ours == "accept":
                    self.assertTrue(accepted, message)
                else:
                    self.assertFalse(accepted, "accepted")
                    self.assertIn(vector.ours, message)

    def test_disagreements_with_gpg_are_named_policies(self):
        for vector in vectors():
            with self.subTest(vector=vector.name):
                ours = vector.ours == "accept"
                if vector.gpg is not None and ours != vector.gpg:
                    self.assertIn(vector.policy, POLICY,
                                  "ours and gpg differ without a policy")
                if vector.policy:
                    self.assertIn(vector.policy, POLICY)


@unittest.skipUnless(GPG, "gpg is not installed to confirm the vectors")
class ConfirmedByGpg(unittest.TestCase):
    """gpg gives each vector the verdict recorded for it."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.homes = {}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def home(self, block):
        if block not in self.homes:
            home = Path(self._tmp.name) / f"gnupg{len(self.homes)}"
            home.mkdir(mode=0o700)
            subprocess.run([GPG, "--batch", "--quiet", "--import"],
                           input=block.encode(), capture_output=True,
                           env=dict(os.environ, GNUPGHOME=str(home)))
            self.homes[block] = home
        return self.homes[block]

    def gpg_accepts(self, vector):
        work = Path(self._tmp.name)
        (work / "sig.asc").write_text(vector.signature)
        (work / "data").write_bytes(vector.data)
        files = [str(work / "sig.asc")]
        if not vector.clearsigned:
            files.append(str(work / "data"))
        result = subprocess.run(
            [GPG, "--batch", "--quiet", "--verify", *files], capture_output=True,
            env=dict(os.environ, GNUPGHOME=str(self.home(vector.block))))
        return result.returncode == 0

    def test_gpg_agrees_with_every_recorded_verdict(self):
        for vector in vectors():
            if vector.gpg is None:
                continue
            with self.subTest(vector=vector.name):
                self.assertEqual(self.gpg_accepts(vector), vector.gpg)


class FailsClosed(unittest.TestCase):
    """Property 5, exhaustively: truncations and byte mutations."""

    def test_a_fingerprint_that_is_not_text_fails_closed(self):
        good = sign(DATA, Spec(KEY))
        for fingerprint in (None, 123, KEY.fpr_bytes):
            with self.subTest(fingerprint=fingerprint):
                with self.assertRaises(SignatureError):
                    verify(DATA, good, BLOCK, fingerprint, now=NOW)

    def test_oversized_armor_is_refused_before_decoding(self):
        import time as clock
        huge = armor(packet(2, b"\x04" + b"\x00" * (4 * 1024 * 1024)))
        start = clock.monotonic()
        with self.assertRaises(SignatureError) as caught:
            verify(DATA, huge, BLOCK, KEY.fingerprint, now=NOW)
        self.assertIn("larger than", str(caught.exception))
        self.assertLess(clock.monotonic() - start, 0.5)

    def check(self, signature):
        return verify(DATA, signature, BLOCK, KEY.fingerprint, now=NOW)

    def test_every_truncation_fails_closed(self):
        body = packet(2, GOOD)
        for length in range(len(body)):
            with self.subTest(length=length):
                with self.assertRaises(SignatureError):
                    self.check(armor(body[:length]))

    def test_byte_mutations_fail_closed_or_change_nothing(self):
        body = packet(2, GOOD)
        rng = random.Random(4)
        for _ in range(3000):
            mutated = bytearray(body)
            mutated[rng.randrange(len(body))] = rng.randrange(256)
            try:
                self.check(armor(bytes(mutated)))
            except SignatureError:
                continue
            self.assertEqual(bytes(mutated), body, "a changed signature verified")

    def check_clearsigned(self, text):
        return verify_clearsigned(text, DSA_BLOCK, DSA_KEY.fingerprint,
                                  now=NOW, hash_exception="sha1")

    def test_every_truncation_of_a_clearsigned_message_fails_closed(self):
        good = clearsign(LINES, Spec(DSA_KEY, hash_alg=2))
        self.check_clearsigned(good)
        end = good.index("-----END PGP SIGNATURE-----") + len("-----END PGP SIGNATURE-----")
        for length in range(end):
            with self.subTest(length=length):
                with self.assertRaises(SignatureError):
                    self.check_clearsigned(good[:length])

    def test_character_mutations_of_a_clearsigned_message_fail_closed(self):
        """A changed character is refused, or changes nothing that is
        signed: only trailing whitespace and line endings may differ."""
        good = clearsign(LINES, Spec(DSA_KEY, hash_alg=2))
        signed = self.check_clearsigned(good)
        rng = random.Random(7)
        alphabet = "-:= \t\r\n0aAzZ/+"
        for _ in range(3000):
            chars = list(good)
            chars[rng.randrange(len(chars))] = rng.choice(alphabet)
            mutated = "".join(chars)
            try:
                result = self.check_clearsigned(mutated)
            except SignatureError:
                continue
            self.assertEqual(result, signed, f"a changed message verified:\n{mutated}")

    def test_control_characters_in_signed_lines_are_refused(self):
        """A line gpg reads as one must never be split by the manager:
        any control character but tab is refused, even when signed."""
        for ch in "\r\x0b\x0c\x1c\x1d\x1e\x00\x7f":
            with self.subTest(ch=repr(ch)):
                line = f"{'a' * 64}  safe.zip{ch}{'b' * 64}  other.zip"
                good = clearsign([line], Spec(DSA_KEY, hash_alg=2))
                with self.assertRaises(SignatureError) as caught:
                    self.check_clearsigned(good)
                self.assertIn("control character", str(caught.exception))

    def test_tabs_and_crlf_line_endings_are_accepted(self):
        good = clearsign(["a\tb", "c"], Spec(DSA_KEY, hash_alg=2))
        self.assertEqual(self.check_clearsigned(good.replace("\n", "\r\n")),
                         self.check_clearsigned(good))

    def test_malformed_key_blocks_fail_closed(self):
        good = sign(DATA, Spec(KEY))
        blocks = {
            "empty key packet": armor(packet(6, b"\x04"), "PUBLIC KEY BLOCK"),
            "truncated key": armor(packet(6, KEY.body[:-3]), "PUBLIC KEY BLOCK"),
            "oversized key packet": armor(packet(6, b"\x04" + b"\x00" * 70000),
                                          "PUBLIC KEY BLOCK"),
            "signature armor": armor(packet(6, KEY.body), "SIGNATURE"),
            "n is zero": armor(packet(6, b"\x04\x00\x00\x00\x00\x01\x00\x00"
                                         b"\x00\x02\x01\x00\x01"), "PUBLIC KEY BLOCK"),
        }
        for label, block in blocks.items():
            with self.subTest(block=label):
                with self.assertRaises(SignatureError):
                    verify(DATA, good, block, KEY.fingerprint, now=NOW)


class ReviewFindings(unittest.TestCase):
    """Fixes for the findings of the reviews of openpgp.py at a00481b,
    in lang/en/docs/reviews/; the IDs are GPT-6.2's."""

    def check_clearsigned(self, text):
        return verify_clearsigned(text, DSA_BLOCK, DSA_KEY.fingerprint,
                                  now=NOW, hash_exception="sha1")

    def test_f10_armor_must_stand_alone(self):
        good = sign(DATA, Spec(KEY))
        verify(DATA, good, BLOCK, KEY.fingerprint, now=NOW)
        verify(DATA, "\n \n" + good + "\n\n", BLOCK, KEY.fingerprint, now=NOW)
        for name, text in [("text before", "prefix\n" + good),
                           ("text after", good + "suffix\n"),
                           ("no blank line", good.replace("-----\n\n", "-----\n", 1)),
                           ("header, no blank line",
                            good.replace("-----\n\n", "-----\nComment: x\n", 1))]:
            with self.subTest(name):
                with self.assertRaises(SignatureError):
                    verify(DATA, text, BLOCK, KEY.fingerprint, now=NOW)

    def test_f10_an_armor_header_before_the_blank_line_is_accepted(self):
        good = sign(DATA, Spec(KEY)).replace("-----\n\n", "-----\nComment: x\n\n", 1)
        verify(DATA, good, BLOCK, KEY.fingerprint, now=NOW)

    def test_f11_the_clock_must_be_a_finite_time(self):
        good = sign(DATA, Spec(KEY))
        for now in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(now=now):
                with self.assertRaises(SignatureError) as caught:
                    verify(DATA, good, BLOCK, KEY.fingerprint, now=now)
                self.assertIn("finite", str(caught.exception))

    def test_f11_a_signature_expires_at_its_expiry_time(self):
        hashed = created() + sub(3, (100).to_bytes(4, "big")) + issuer_fpr(KEY)
        good = sign(DATA, Spec(KEY, hashed=hashed))
        verify(DATA, good, BLOCK, KEY.fingerprint, now=CREATED + 99)
        for now in (CREATED + 100, CREATED + 101):
            with self.subTest(now=now):
                with self.assertRaises(SignatureError) as caught:
                    verify(DATA, good, BLOCK, KEY.fingerprint, now=now)
                self.assertIn("expired", str(caught.exception))

    def test_f12_only_empty_lines_may_follow_the_signature(self):
        good = clearsign(LINES, Spec(DSA_KEY, hash_alg=2))
        signed = self.check_clearsigned(good)
        self.assertEqual(self.check_clearsigned(good + "\n\n"), signed)
        self.assertEqual(self.check_clearsigned(good.replace("\n", "\r\n")), signed)
        for name, suffix in [("spaces", " \n"), ("a tab", "\t\n"),
                             ("a final CR", "\r"), ("text", "unsigned\n")]:
            with self.subTest(name):
                with self.assertRaises(SignatureError):
                    self.check_clearsigned(good + suffix)

    def test_f5_the_pinned_key_is_a_sound_dsa_key(self):
        """The pinned key is fixed in manager.yaml, so its parameters are
        checked here rather than on every run: p and q prime, of 1024 and
        160 bits, q dividing p - 1, and g and y of order q."""
        [key] = [k for k in keys(RCLONE_KEY["public_key"])
                 if k.fingerprint == RCLONE_KEY["fingerprint"]]
        p, q, g, y = key.params
        self.assertEqual((p.bit_length(), q.bit_length()), (1024, 160))
        self.assertTrue(probably_prime(p), "p is not prime")
        self.assertTrue(probably_prime(q), "q is not prime")
        self.assertEqual((p - 1) % q, 0)
        self.assertTrue(1 < g < p and pow(g, q, p) == 1)
        self.assertTrue(1 < y < p and pow(y, q, p) == 1)


def probably_prime(n, rounds=64):
    """Miller-Rabin with fixed random bases: wrong for a composite with
    probability below 4**-64."""
    if n < 4:
        return n in (2, 3)
    d, r = n - 1, 0
    while d % 2 == 0:
        d, r = d // 2, r + 1
    rng = random.Random(n)
    for _ in range(rounds):
        x = pow(rng.randrange(2, n - 1), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


if __name__ == "__main__":
    unittest.main()
