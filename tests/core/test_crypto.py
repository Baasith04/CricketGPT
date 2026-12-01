"""
Unit tests for app.core.crypto — AES-256-GCM Envelope Encryption
"""

import base64
import os
import pytest

from app.core.crypto import (
    CURRENT_ENVELOPE_VERSION,
    CredentialDecryptionError,
    CryptoConfigurationError,
    decrypt_credential,
    encrypt_credential,
    parse_key_bytes,
    probe_encryption_key,
)

# Test 32-byte keys in various valid formats
RAW_32_BYTES = b"01234567890123456789012345678901"
BASE64_KEY = base64.urlsafe_b64encode(RAW_32_BYTES).decode("ascii")
HEX_KEY = RAW_32_BYTES.hex()


def test_parse_key_bytes_valid_formats():
    assert parse_key_bytes(BASE64_KEY) == RAW_32_BYTES
    assert parse_key_bytes(HEX_KEY) == RAW_32_BYTES
    assert parse_key_bytes(RAW_32_BYTES.decode("ascii")) == RAW_32_BYTES


def test_parse_key_bytes_invalid():
    with pytest.raises(CryptoConfigurationError):
        parse_key_bytes("")

    with pytest.raises(CryptoConfigurationError):
        parse_key_bytes("too_short_key")

    with pytest.raises(CryptoConfigurationError):
        parse_key_bytes("a" * 16)  # 16 bytes is not 32 bytes


def test_encrypt_decrypt_roundtrip():
    key = RAW_32_BYTES
    plaintext = "gho_test_oauth_access_token_super_secret"

    envelope = encrypt_credential(plaintext, key_bytes=key)
    assert envelope.startswith(f"{CURRENT_ENVELOPE_VERSION}:")

    parts = envelope.split(":")
    assert len(parts) == 4
    version, nonce_b64, ct_b64, tag_b64 = parts
    assert version == CURRENT_ENVELOPE_VERSION
    assert len(base64.urlsafe_b64decode(nonce_b64)) == 12
    assert len(base64.urlsafe_b64decode(tag_b64)) == 16

    decrypted = decrypt_credential(envelope, key_bytes=key)
    assert decrypted == plaintext


def test_nonce_uniqueness_for_identical_plaintext():
    key = RAW_32_BYTES
    plaintext = "identical_token"

    env1 = encrypt_credential(plaintext, key_bytes=key)
    env2 = encrypt_credential(plaintext, key_bytes=key)

    # Different random nonces must produce different envelopes
    assert env1 != env2

    parts1 = env1.split(":")
    parts2 = env2.split(":")
    assert parts1[1] != parts2[1]  # nonces differ
    assert parts1[2] != parts2[2]  # ciphertexts differ


def test_tampered_ciphertext_rejection():
    key = RAW_32_BYTES
    plaintext = "secret_value"
    envelope = encrypt_credential(plaintext, key_bytes=key)
    parts = envelope.split(":")

    # Flip one character in ciphertext
    ct_chars = list(parts[2])
    ct_chars[0] = "B" if ct_chars[0] == "A" else "A"
    tampered_envelope = f"{parts[0]}:{parts[1]}:{''.join(ct_chars)}:{parts[3]}"

    with pytest.raises(CredentialDecryptionError, match="cryptographic authentication tag mismatch|Envelope contains corrupted"):
        decrypt_credential(tampered_envelope, key_bytes=key)


def test_tampered_tag_rejection():
    key = RAW_32_BYTES
    plaintext = "secret_value"
    envelope = encrypt_credential(plaintext, key_bytes=key)
    parts = envelope.split(":")

    # Tamper with tag
    tag_chars = list(parts[3])
    tag_chars[0] = "X" if tag_chars[0] != "X" else "Y"
    tampered_envelope = f"{parts[0]}:{parts[1]}:{parts[2]}:{''.join(tag_chars)}"

    with pytest.raises(CredentialDecryptionError):
        decrypt_credential(tampered_envelope, key_bytes=key)


def test_wrong_key_rejection():
    key1 = RAW_32_BYTES
    key2 = b"12345678901234567890123456789012"
    plaintext = "secret_data"

    envelope = encrypt_credential(plaintext, key_bytes=key1)
    with pytest.raises(CredentialDecryptionError):
        decrypt_credential(envelope, key_bytes=key2)


def test_unsupported_version_rejection():
    key = RAW_32_BYTES
    invalid_envelope = f"v99:{BASE64_KEY}:{BASE64_KEY}:{BASE64_KEY}"
    with pytest.raises(CredentialDecryptionError, match="Unsupported envelope version"):
        decrypt_credential(invalid_envelope, key_bytes=key)


def test_probe_encryption_key_success(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN_ENCRYPTION_KEY", BASE64_KEY)
    assert probe_encryption_key() is True


def test_probe_encryption_key_missing(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN_ENCRYPTION_KEY", raising=False)
    monkeypatch.delenv("ENCRYPTION_SECRET_KEY", raising=False)
    with pytest.raises(CryptoConfigurationError):
        probe_encryption_key()
