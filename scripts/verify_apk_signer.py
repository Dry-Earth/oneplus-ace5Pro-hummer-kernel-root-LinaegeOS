#!/usr/bin/env python3
"""Verify an APK's v2 signer certificate against the FinaSU manager pin.

FinaSU's kernel verifies the manager APK with the first certificate from the
APK Signature Scheme v2 block (and rejects v3 / v3.1 blocks).  This script
performs the same check on the downloaded official manager APK before it is
published, so a future FinaSU release that rotates its signing key fails the
build instead of producing an APK the kernel will refuse.

Usage:
  verify_apk_signer.py FinaSU-manager.apk --size 0x2cc --hash <sha256>
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys

SIG_BLOCK_MAGIC = b"APK Sig Block 42"
V2_SCHEME_ID = 0x7109871A
V3_SCHEME_ID = 0xF05368C0
V3_1_SCHEME_ID = 0x1B93AD61
EOCD_MAGIC = b"PK\x05\x06"


def fail(message: str) -> "NoReturn":  # type: ignore[name-defined]
    raise SystemExit(f"APK signer check failed: {message}")


def read_length_prefixed(data: bytes, offset: int, what: str) -> tuple[bytes, int]:
    if offset + 4 > len(data):
        fail(f"truncated {what} length")
    (length,) = struct.unpack_from("<I", data, offset)
    start = offset + 4
    end = start + length
    if end > len(data):
        fail(f"{what} length out of bounds")
    return data[start:end], end


def extract_v2_cert(apk: bytes) -> bytes:
    eocd = apk.rfind(EOCD_MAGIC)
    if eocd < 0 or eocd + 22 > len(apk):
        fail("not a zip file (no EOCD)")
    (comment_len,) = struct.unpack_from("<H", apk, eocd + 20)
    if eocd + 22 + comment_len != len(apk):
        fail("invalid EOCD comment length")
    (cd_offset,) = struct.unpack_from("<I", apk, eocd + 16)
    if cd_offset < 32 or cd_offset > len(apk):
        fail("invalid central directory offset")
    if apk[cd_offset - 16 : cd_offset] != SIG_BLOCK_MAGIC:
        fail("no APK Signing Block (v2 signature required)")

    (size2,) = struct.unpack_from("<Q", apk, cd_offset - 24)
    block_start = cd_offset - (size2 + 8)
    if block_start < 0 or block_start + 8 > cd_offset - 24:
        fail("invalid APK Signing Block size")
    (size1,) = struct.unpack_from("<Q", apk, block_start)
    if size1 != size2:
        fail("APK Signing Block size mismatch")

    blocks: dict[int, bytes] = {}
    pos = block_start + 8
    end = cd_offset - 24
    while pos < end:
        if pos + 12 > end:
            fail("truncated APK Signing Block pair")
        (pair_len,) = struct.unpack_from("<Q", apk, pos)
        if pair_len < 4 or pos + 8 + pair_len > end:
            fail("invalid APK Signing Block pair length")
        (pair_id,) = struct.unpack_from("<I", apk, pos + 8)
        blocks[pair_id] = apk[pos + 12 : pos + 8 + pair_len]
        pos += 8 + pair_len
    if pos != end:
        fail("APK Signing Block trailing bytes")

    if V3_SCHEME_ID in blocks or V3_1_SCHEME_ID in blocks:
        fail("unexpected v3 / v3.1 signature scheme (FinaSU accepts v2 only)")
    if V2_SCHEME_ID not in blocks:
        fail("no v2 signature block")

    signers, _ = read_length_prefixed(blocks[V2_SCHEME_ID], 0, "v2 signers")
    signer, _ = read_length_prefixed(signers, 0, "v2 signer")
    signed_data, pos = read_length_prefixed(signer, 0, "signed data")
    # signatures sequence
    _, pos = read_length_prefixed(signer, pos, "signatures")
    # optional public key (v2 signer has it; v3 does not, but v3 is rejected)
    _, pos = read_length_prefixed(signer, pos, "public key")

    # signed data: digests, certificates, additional attributes
    _, pos = read_length_prefixed(signed_data, 0, "digests")
    certificates, _ = read_length_prefixed(signed_data, pos, "certificates")
    cert, _ = read_length_prefixed(certificates, 0, "signer certificate")
    if not cert:
        fail("empty signer certificate")
    return cert


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("apk", help="APK file to verify")
    parser.add_argument("--size", required=True, help="expected certificate DER length (e.g. 0x2cc)")
    parser.add_argument("--hash", required=True, help="expected certificate SHA-256 hex")
    args = parser.parse_args()

    expected_size = int(args.size, 0)
    expected_hash = args.hash.strip().lower()
    with open(args.apk, "rb") as handle:
        apk = handle.read()

    cert = extract_v2_cert(apk)
    actual_hash = hashlib.sha256(cert).hexdigest()
    actual_size = len(cert)
    print(
        f"APK v2 signer certificate: size={actual_size} (0x{actual_size:x}) "
        f"sha256={actual_hash}"
    )
    if actual_size != expected_size or actual_hash != expected_hash:
        fail(
            "signer certificate mismatch: "
            f"expected size={expected_size} (0x{expected_size:x}) hash={expected_hash}, "
            f"got size={actual_size} (0x{actual_size:x}) hash={actual_hash}"
        )
    print("FinaSU manager APK signer certificate matches kernel pin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
