#!/usr/bin/env python3
r"""
encrypt_oceanography.py

Encrypts:
 C:\Users\Rajshree\Desktop\SIH\Oceanography.csv
and writes:
 C:\Users\Rajshree\Desktop\SIH\Oceanography.csv.enc

Passphrase:
 - If environment variable ENC_PASSPHRASE is set, it will be used (non-interactive).
 - Otherwise you will be prompted (hidden).
"""

import os
import sys
import getpass
import base64
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# ----- CONFIG -----
INPUT_PATH = r"C:\Users\Rajshree\Desktop\SIH\Oceanography.csv"
OUTPUT_PATH = INPUT_PATH + ".enc"
MAGIC = b"ENCv1"
SALT_SIZE = 16
NONCE_SIZE = 12
KDF_ITERS = 200_000
# ------------------

def derive_key(passphrase: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERS,
    )
    return kdf.derive(passphrase)

def encrypt_file(in_path: str = INPUT_PATH, out_path: str = OUTPUT_PATH):
    if not os.path.isfile(in_path):
        raise FileNotFoundError(f"Input file not found: {in_path}")

    with open(in_path, "rb") as f:
        plaintext = f.read()

    env_pass = os.environ.get("ENC_PASSPHRASE")
    if env_pass:
        passphrase = env_pass.encode("utf-8")
    else:
        passphrase = getpass.getpass("Enter passphrase: ").encode("utf-8")
        pass_confirm = getpass.getpass("Confirm passphrase: ").encode("utf-8")
        if passphrase != pass_confirm:
            print("Passphrases do not match. Aborting.")
            sys.exit(1)

    salt = os.urandom(SALT_SIZE)
    key = derive_key(passphrase, salt)
    aesgcm = AESGCM(key)
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data=None)

    with open(out_path, "wb") as out:
        out.write(MAGIC)
        out.write(salt)
        out.write(nonce)
        out.write(ciphertext)

    # best-effort cleanup
    del key, aesgcm, plaintext, passphrase
    if 'pass_confirm' in locals():
        del pass_confirm

    print(f"Encrypted -> {out_path}")

if _name_ == "_main_":
    encrypt_file()