#!/usr/bin/env python3
r"""
decrypt_oceanography.py

Decrypts:
 C:\Users\Rajshree\Desktop\SIH\Oceanography.csv.enc
and writes:
 C:\Users\Rajshree\Desktop\SIH\Oceanography_decrypted.csv

Passphrase:
 - If environment variable ENC_PASSPHRASE is set, it will be used (non-interactive).
 - Otherwise you will be prompted (hidden).
"""

import os
import sys
import getpass
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

INPUT_PATH = r"C:\Users\Rajshree\Desktop\SIH\Oceanography.csv.enc"
OUTPUT_PATH = r"C:\Users\Rajshree\Desktop\SIH\Oceanography_decrypted.csv"
MAGIC = b"ENCv1"
SALT_SIZE = 16
NONCE_SIZE = 12
KDF_ITERS = 200_000

def derive_key(passphrase: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERS,
    )
    return kdf.derive(passphrase)

def decrypt_file(in_path: str = INPUT_PATH, out_path: str = OUTPUT_PATH):
    if not os.path.isfile(in_path):
        raise FileNotFoundError(f"Encrypted file not found: {in_path}")

    with open(in_path, "rb") as f:
        magic = f.read(len(MAGIC))
        if magic != MAGIC:
            raise ValueError("File format mismatch (bad magic).")
        salt = f.read(SALT_SIZE)
        nonce = f.read(NONCE_SIZE)
        ciphertext = f.read()

    env_pass = os.environ.get("ENC_PASSPHRASE")
    if env_pass:
        passphrase = env_pass.encode("utf-8")
    else:
        passphrase = getpass.getpass("Enter passphrase to decrypt: ").encode("utf-8")

    key = derive_key(passphrase, salt)
    aesgcm = AESGCM(key)
    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data=None)
    except Exception:
        print("Decryption failed — incorrect passphrase or corrupted file.")
        sys.exit(1)

    with open(out_path, "wb") as out:
        out.write(plaintext)

    # cleanup
    del key, aesgcm, plaintext, passphrase
    print(f"Decrypted -> {out_path}")

if _name_ == "_main_":
    decrypt_file()