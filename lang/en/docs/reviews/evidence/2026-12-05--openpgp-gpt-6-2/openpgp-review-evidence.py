#!/usr/bin/env python3
"""Reconstructed review evidence, not the original unretained script.
Run: python3 openpgp-review-evidence.py /path/to/openpgp.py
Standard library only. Parser checks do not establish signature validity.
"""
import hashlib
import importlib.util
import pathlib
import platform
import random
import sys
import types

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'openpgp.py').resolve()
print('Source SHA256:', hashlib.sha256(path.read_bytes()).hexdigest())
print('Python:', platform.python_version(), 'Platform:', platform.platform())
pkg = types.ModuleType('review_target')
pkg.__path__ = [str(path.parent)]
errors = types.ModuleType('review_target.errors')
errors.ManagerError = type('ManagerError', (Exception,), {})
sys.modules[pkg.__name__] = pkg
sys.modules[errors.__name__] = errors
spec = importlib.util.spec_from_file_location('review_target.openpgp', path)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

def observe(label, fn):
    try:
        result = fn()
    except m.SignatureError:
        print(label + ': SignatureError')
    else:
        print(label + ': accepted', repr(result))

armor = '-----BEGIN PGP SIGNATURE-----\n\nYQ==\n-----END PGP SIGNATURE-----'
observe('F10 baseline', lambda: m.dearmor(armor, 'SIGNATURE'))
observe('F10 surrounding text', lambda: m.dearmor('prefix\n'+armor+'\nsuffix', 'SIGNATURE'))
observe('F10 missing separator', lambda: m.dearmor(armor.replace('\n\n', '\n'), 'SIGNATURE'))
fpr = '12' * 20
sig = m.Signature(1, 17, 2, b'', [(m.SUB_CREATED, False, (100).to_bytes(4,'big')), (m.SUB_EXPIRES, False, (10).to_bytes(4,'big')), (m.SUB_ISSUER_FPR, False, b'\x04'+bytes.fromhex(fpr))], [], b'\0\0', [1,1])
for now in (109,110,111,float('nan')):
    observe('F11 now='+str(now), lambda: m.check_subpackets(sig,fpr,now))
clear = m.SIGNED_BEGIN+'\nHash: SHA1\n\nhello\n'+armor
for label, suffix in [('baseline',''), ('whitespace suffix','\n \t'), ('bare CR','\r'), ('substantive suffix','\nunsigned')]:
    observe('F12 '+label, lambda: m.read_clearsigned(clear+suffix)[1])

rng = random.Random(42)
counts = {'packets': [0,0,0], 'subpackets': [0,0,0]}
for _ in range(10000):
    data = rng.randbytes(rng.randrange(256))
    for name, fn in [('packets', lambda: list(m.packets(data))), ('subpackets', lambda: m.subpackets(data))]:
        try:
            fn()
        except m.SignatureError:
            counts[name][0] += 1
        except Exception as exc:
            counts[name][2] += 1
            print('Unexpected:', name, type(exc).__name__, data.hex())
        else:
            counts[name][1] += 1
print('Counts: SignatureError, structurally accepted, unexpected')
for name, count in counts.items():
    print(name, *count)
print('Total:', *map(sum,zip(*counts.values())))
if any(c[2] for c in counts.values()):
    sys.exit(1)
