"""
CricketGPT — Cryptographic Security & Envelope Encryption Module

Implements AES-256-GCM envelope encryption for sensitive credentials at rest
(e.g., third-party OAuth access tokens) and provides startup key validation.

Security properties:
- Uses authenticated encryption with associated data (AEAD) via AES-256-GCM.
- Generates a unique, cryptographically secure 12-byte nonce for EVERY encryption operation.
- Envelope format: v{version}:{nonce_b64}:{ciphertext_b64}:{tag_b64}
  Supports versioned key rotation without breaking existing records.
- Zero credential exposure: Decryption failures or validation errors never echo plaintext.
- Startup probe: Validates encryption key presence, length, and round-trip functionality at boot.
"""

from __future__ import annotations

import base64
import binascii
import logging
import os
from typing import Optional

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

logger = logging.getLogger(__name__)

CURRENT_ENVELOPE_VERSION = "v1"
NONCE_LENGTH_BYTES = 12
KEY_LENGTH_BYTES = 32  # 256 bits


class CryptoConfigurationError(RuntimeError):
    """Raised when the cryptographic configuration or key is invalid/missing."""
    pass


class CredentialDecryptionError(ValueError):
    """Raised when decrypting a credential fails (tampering, wrong key, or bad envelope)."""
    pass


def parse_key_bytes(raw_key: str) -> bytes:
    """
    Parse a raw encryption key string into exactly 32 bytes (256 bits).
    Supports:
    1. Base64 / URL-safe Base64 encoded string (43 or 44 chars)
    2. Hex-encoded string (64 chars)
    3. Exact 32-byte raw ASCII string
    """
    if not raw_key or not isinstance(raw_key, str):
        raise CryptoConfigurationError("Encryption key is missing or empty.")

    cleaned = raw_key.strip()

    # Try Base64 decoding
    try:
        # Standard or URL-safe base64 with padding
        padded = cleaned + "=" * (-len(cleaned) % 4)
        decoded = base64.urlsafe_b64decode(padded)
        if len(decoded) == KEY_LENGTH_BYTES:
            return decoded
    except (binascii.Error, ValueError):
        pass

    # Try Hex decoding
    if len(cleaned) == 64:
        try:
            decoded = bytes.fromhex(cleaned)
            if len(decoded) == KEY_LENGTH_BYTES:
                return decoded
        except (ValueError, binascii.Error):
            pass

    # Check raw byte length
    encoded = cleaned.encode("utf-8")
    if len(encoded) == KEY_LENGTH_BYTES:
        return encoded

    raise CryptoConfigurationError(
        f"Encryption key must be exactly 32 bytes (256 bits). "
        f"Provided key length resolved to {len(encoded)} raw bytes."
    )


def get_encryption_key() -> bytes:
    """
    Retrieve and validate the master encryption key from the environment.
    Reads GITHUB_TOKEN_ENCRYPTION_KEY or ENCRYPTION_SECRET_KEY.
    """
    raw_key = os.getenv("GITHUB_TOKEN_ENCRYPTION_KEY") or os.getenv("ENCRYPTION_SECRET_KEY")
    if not raw_key:
        raise CryptoConfigurationError(
            "GITHUB_TOKEN_ENCRYPTION_KEY environment variable is not configured. "
            "Please configure a 32-byte Base64 key in your environment."
        )
    return parse_key_bytes(raw_key)


def probe_encryption_key(key_bytes: Optional[bytes] = None) -> bool:
    """
    Perform a startup self-test of the encryption subsystem.
    Executes an in-memory round-trip encryption/decryption probe.
    Fails closed if the probe fails or key is invalid.
    """
    key = key_bytes or get_encryption_key()
    test_plaintext = "cricketgpt_startup_probe_payload"
    encrypted = encrypt_credential(test_plaintext, key_bytes=key)
    decrypted = decrypt_credential(encrypted, key_bytes=key)
    if decrypted != test_plaintext:
        raise CryptoConfigurationError("Cryptographic round-trip probe failed: plaintext mismatch.")
    return True


def encrypt_credential(
    plaintext: str,
    key_bytes: Optional[bytes] = None,
    version: str = CURRENT_ENVELOPE_VERSION,
) -> str:
    """
    Encrypt a plaintext string using AES-256-GCM.
    Returns a versioned envelope string: v{version}:{nonce_b64}:{ciphertext_b64}:{tag_b64}
    """
    if not isinstance(plaintext, str) or not plaintext:
        raise ValueError("Plaintext credential to encrypt must be a non-empty string.")

    key = key_bytes or get_encryption_key()
    aesgcm = AESGCM(key)

    # 1. Generate unique 12-byte nonce
    nonce = os.urandom(NONCE_LENGTH_BYTES)

    # 2. Encrypt (AESGCM appends 16-byte tag to the ciphertext)
    data = plaintext.encode("utf-8")
    ct_with_tag = aesgcm.encrypt(nonce, data, None)

    # 3. Separate ciphertext and tag for envelope formatting
    tag = ct_with_tag[-16:]
    ciphertext = ct_with_tag[:-16]

    # 4. Base64-encode components
    nonce_b64 = base64.urlsafe_b64encode(nonce).decode("ascii")
    ct_b64 = base64.urlsafe_b64encode(ciphertext).decode("ascii")
    tag_b64 = base64.urlsafe_b64encode(tag).decode("ascii")

    return f"{version}:{nonce_b64}:{ct_b64}:{tag_b64}"


def decrypt_credential(
    envelope: str,
    key_bytes: Optional[bytes] = None,
) -> str:
    """
    Decrypt a versioned envelope string using AES-256-GCM.
    Expects format: v{version}:{nonce_b64}:{ciphertext_b64}:{tag_b64}
    """
    if not isinstance(envelope, str) or not envelope:
        raise CredentialDecryptionError("Encrypted envelope must be a non-empty string.")

    parts = envelope.split(":")
    if len(parts) != 4:
        raise CredentialDecryptionError(
            f"Invalid envelope structure: expected 4 colon-separated segments, got {len(parts)}."
        )

    version, nonce_b64, ct_b64, tag_b64 = parts

    if version != CURRENT_ENVELOPE_VERSION:
        raise CredentialDecryptionError(f"Unsupported envelope version: '{version}'.")

    try:
        nonce = base64.urlsafe_b64decode(nonce_b64)
        ciphertext = base64.urlsafe_b64decode(ct_b64)
        tag = base64.urlsafe_b64decode(tag_b64)
    except (binascii.Error, ValueError) as err:
        raise CredentialDecryptionError("Envelope contains corrupted base64 data.") from err

    if len(nonce) != NONCE_LENGTH_BYTES:
        raise CredentialDecryptionError(
            f"Invalid nonce length: expected {NONCE_LENGTH_BYTES} bytes, got {len(nonce)}."
        )

    if len(tag) != 16:
        raise CredentialDecryptionError(
            f"Invalid authentication tag length: expected 16 bytes, got {len(tag)}."
        )

    key = key_bytes or get_encryption_key()
    aesgcm = AESGCM(key)

    try:
        # Recombine ciphertext and tag for cryptography's AESGCM.decrypt()
        ct_with_tag = ciphertext + tag
        decrypted_bytes = aesgcm.decrypt(nonce, ct_with_tag, None)
        return decrypted_bytes.decode("utf-8")
    except InvalidTag as err:
        raise CredentialDecryptionError(
            "Decryption failed: cryptographic authentication tag mismatch (data was tampered or key is wrong)."
        ) from err
    except Exception as err:
        raise CredentialDecryptionError(f"Decryption failed unexpectedly: {type(err).__name__}") from err
