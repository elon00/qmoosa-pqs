"""NIST FIPS 203 (ML-KEM-768) and FIPS 204 (ML-DSA-65) backed by ``pqcrypto``.

NOTE: Replaces an earlier educational/prototype module that had critical
cryptographic flaws (reused constant masking polynomial ``y``, leaked secret
polynomial ``s2`` via hint ``h``, and skipped norm verification, allowing
signature forgery). All operations now delegate directly to PQClean via
``pqcrypto==1.0.0`` (software library, not FIPS 140-3 CMVP certified).
"""

from __future__ import annotations

from typing import Any

KEM_EK_BYTES = 1184
KEM_DK_BYTES = 2400
KEM_CT_BYTES = 1088
KEM_SS_BYTES = 32

DSA_PK_BYTES = 1952
DSA_SK_BYTES = 4032
DSA_SIG_BYTES = 3309


def _require_pqcrypto() -> tuple[Any, Any, type[Exception]]:
    try:
        from pqcrypto import InvalidSignatureError
        from pqcrypto.kem import ml_kem_768
        from pqcrypto.sign import ml_dsa_65
    except ImportError as exc:
        raise RuntimeError(
            "pqcrypto==1.0.0 is required for real ML-KEM-768 / ML-DSA-65 operations. "
            "Install it with: pip install pqcrypto==1.0.0 (no insecure fallback is provided)."
        ) from exc
    return ml_kem_768, ml_dsa_65, InvalidSignatureError


class ML_KEM_768:
    """Real ML-KEM-768 (FIPS 203) backed by ``pqcrypto.kem.ml_kem_768``."""

    @staticmethod
    def keygen(seed: bytes | None = None) -> tuple[bytes, bytes]:
        if seed is not None:
            raise ValueError(
                "Deterministic seed is not supported by pqcrypto.kem.ml_kem_768; omit seed to use OS CSPRNG."
            )
        ml_kem_768, _, _ = _require_pqcrypto()
        ek, dk = ml_kem_768.keygen()
        return bytes(ek), bytes(dk)

    @staticmethod
    def encaps(ek: bytes, seed: bytes | None = None) -> tuple[bytes, bytes]:
        if seed is not None:
            raise ValueError(
                "Deterministic seed is not supported by pqcrypto.kem.ml_kem_768; omit seed to use OS CSPRNG."
            )
        if len(ek) != KEM_EK_BYTES:
            raise ValueError(f"Invalid ML-KEM-768 ek length: expected {KEM_EK_BYTES}, got {len(ek)}")
        ml_kem_768, _, _ = _require_pqcrypto()
        ct, ss = ml_kem_768.encaps(ek)
        return bytes(ct), bytes(ss)

    @staticmethod
    def decaps(dk: bytes, ct: bytes) -> bytes:
        if len(dk) != KEM_DK_BYTES:
            raise ValueError(f"Invalid ML-KEM-768 dk length: expected {KEM_DK_BYTES}, got {len(dk)}")
        if len(ct) != KEM_CT_BYTES:
            raise ValueError(f"Invalid ML-KEM-768 ct length: expected {KEM_CT_BYTES}, got {len(ct)}")
        ml_kem_768, _, _ = _require_pqcrypto()
        return bytes(ml_kem_768.decaps(dk, ct))


class ML_DSA_65:
    """Real ML-DSA-65 (FIPS 204) backed by ``pqcrypto.sign.ml_dsa_65``."""

    @staticmethod
    def keygen(seed: bytes | None = None) -> tuple[bytes, bytes]:
        if seed is not None:
            raise ValueError(
                "Deterministic seed is not supported by pqcrypto.sign.ml_dsa_65; omit seed to use OS CSPRNG."
            )
        _, ml_dsa_65, _ = _require_pqcrypto()
        pk, sk = ml_dsa_65.keygen()
        return bytes(pk), bytes(sk)

    @staticmethod
    def sign(sk: bytes, message: bytes) -> bytes:
        if len(sk) != DSA_SK_BYTES:
            raise ValueError(f"Invalid ML-DSA-65 sk length: expected {DSA_SK_BYTES}, got {len(sk)}")
        _, ml_dsa_65, _ = _require_pqcrypto()
        return bytes(ml_dsa_65.sign(sk, message))

    @staticmethod
    def verify(pk: bytes, message: bytes, sig: bytes) -> bool:
        if len(pk) != DSA_PK_BYTES or len(sig) != DSA_SIG_BYTES:
            return False
        _, ml_dsa_65, InvalidSignatureError = _require_pqcrypto()
        try:
            ml_dsa_65.verify(pk, message, sig)
        except (InvalidSignatureError, ValueError, TypeError):
            return False
        return True


class PQCKATRunner:
    """Self-test runner over real ``pqcrypto`` ML-KEM-768 and ML-DSA-65.

    NOTE: Exercises live roundtrips, tampering, and wrong-key rejection. Does
    NOT assert official NIST ACVP/KAT provenance.
    """

    @classmethod
    def run_all_kats(cls) -> dict[str, Any]:
        ek, dk = ML_KEM_768.keygen()
        ct, ss_enc = ML_KEM_768.encaps(ek)
        ss_dec = ML_KEM_768.decaps(dk, ct)
        _, wrong_dk = ML_KEM_768.keygen()
        bad_ct = bytearray(ct)
        bad_ct[0] ^= 0x01
        kem_roundtrip = ss_enc == ss_dec and len(ss_enc) == KEM_SS_BYTES
        kem_implicit = (
            ML_KEM_768.decaps(wrong_dk, ct) != ss_enc
            and ML_KEM_768.decaps(dk, bytes(bad_ct)) != ss_enc
        )
        kem_wire = len(ek) == KEM_EK_BYTES and len(dk) == KEM_DK_BYTES and len(ct) == KEM_CT_BYTES and len(ss_enc) == KEM_SS_BYTES
        kem_ok = kem_roundtrip and kem_implicit and kem_wire

        pk, sk = ML_DSA_65.keygen()
        msg = b"QMoosa-PQS pqcrypto ML-DSA-65 self-test"
        sig = ML_DSA_65.sign(sk, msg)
        bad_sig = bytearray(sig)
        bad_sig[len(bad_sig) // 2] ^= 0x01
        wrong_pk, _ = ML_DSA_65.keygen()
        dsa_wire = len(pk) == DSA_PK_BYTES and len(sk) == DSA_SK_BYTES and len(sig) == DSA_SIG_BYTES
        dsa_sig_ok = ML_DSA_65.verify(pk, msg, sig)
        dsa_msg_tamper = not ML_DSA_65.verify(pk, msg + b"!", sig)
        dsa_sig_tamper = not ML_DSA_65.verify(pk, msg, bytes(bad_sig))
        dsa_wrong_key = not ML_DSA_65.verify(wrong_pk, msg, sig)
        dsa_zero_forge = not ML_DSA_65.verify(pk, msg, b"\x00" * DSA_SIG_BYTES)
        dsa_ok = dsa_wire and dsa_sig_ok and dsa_msg_tamper and dsa_sig_tamper and dsa_wrong_key and dsa_zero_forge

        return {
            "official_nist_kat_provenance_verified": False,
            "backend": "pqcrypto==1.0.0 (PQClean)",
            "ml_kem_768": {
                "status": "PASS" if kem_ok else "FAILED",
                "wire_bytes": KEM_CT_BYTES,
                "wire_format_verified": kem_wire,
                "roundtrip_verified": kem_roundtrip,
                "implicit_rejection_verified": kem_implicit,
            },
            "ml_dsa_65": {
                "status": "PASS" if dsa_ok else "FAILED",
                "wire_bytes": DSA_SIG_BYTES,
                "wire_format_verified": dsa_wire,
                "signature_verified": dsa_sig_ok,
                "tampered_message_rejected": dsa_msg_tamper,
                "tampered_signature_rejected": dsa_sig_tamper,
                "wrong_key_rejected": dsa_wrong_key,
                "zero_forge_rejected": dsa_zero_forge,
            },
            "status": "ROUNDTRIP_AND_TAMPER_TESTS_PASS" if (kem_ok and dsa_ok) else "FAILED",
        }
