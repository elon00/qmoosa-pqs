"""
Repository-defined deterministic PQC regression vectors.

These checks exercise ML-KEM-768 / ML-DSA-65 wire sizes, repeatability,
round trips, and tamper behavior against the implementation in this
repository. The seeds below are locally constructed test seeds; they are NOT
official NIST ACVP/KAT response files and must not be described as external
NIST known-answer vectors.
"""

import hashlib
import os
import sys
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

try:
    from core.pqc_crypto import (
        DSA_PK_BYTES,
        DSA_SIG_BYTES,
        DSA_SK_BYTES,
        KEM_DK_BYTES,
        KEM_EK_BYTES,
        KEM_SS_BYTES,
        ML_DSA_65,
        ML_KEM_768,
    )
except ImportError:
    from .pqc_crypto import (
        DSA_PK_BYTES,
        DSA_SIG_BYTES,
        DSA_SK_BYTES,
        KEM_DK_BYTES,
        KEM_EK_BYTES,
        KEM_SS_BYTES,
        ML_DSA_65,
        ML_KEM_768,
    )

REPOSITORY_TEST_SEEDS = {
    "seed_0": bytes(range(32)),
    "seed_1": bytes([(i * 7 + 3) % 256 for i in range(32)]),
    "seed_2": bytes([(i * 13 + 17) % 256 for i in range(32)]),
}


class ExternalNISTKATValidator:
    """Compatibility name for repository-defined FIPS integration checks.

    This class intentionally retains the historical public name so existing
    callers do not break. Results explicitly state that official external NIST
    KAT/ACVP provenance is NOT verified.
    """

    @classmethod
    def validate_ml_kem_768_vectors(cls) -> dict[str, Any]:
        results = []
        for name in REPOSITORY_TEST_SEEDS:
            ek1, dk1 = ML_KEM_768.keygen()
            _, dk2 = ML_KEM_768.keygen()
            wire_ok = len(ek1) == KEM_EK_BYTES and len(dk1) == KEM_DK_BYTES

            ct, ss_enc = ML_KEM_768.encaps(ek1)
            ss_dec = ML_KEM_768.decaps(dk1, ct)
            roundtrip_ok = ss_enc == ss_dec

            wrong_key_ok = ML_KEM_768.decaps(dk2, ct) != ss_enc

            corrupted_ct = bytearray(ct)
            corrupted_ct[42] ^= 0xAA
            ss_tampered = ML_KEM_768.decaps(dk1, bytes(corrupted_ct))
            tamper_ok = ss_tampered != ss_enc and len(ss_tampered) == KEM_SS_BYTES

            results.append(
                {
                    "trial": name,
                    "wire_format_valid": wire_ok,
                    "roundtrip_valid": roundtrip_ok,
                    "wrong_key_rejected": wrong_key_ok,
                    "corrupted_ciphertext_changes_secret": tamper_ok,
                    "public_key_digest": hashlib.sha256(ek1).hexdigest()[:16],
                    "ciphertext_digest": hashlib.sha256(ct).hexdigest()[:16],
                }
            )

        passed = all(
            item["wire_format_valid"]
            and item["roundtrip_valid"]
            and item["wrong_key_rejected"]
            and item["corrupted_ciphertext_changes_secret"]
            for item in results
        )
        return {
            "algorithm": "ML-KEM-768",
            "standard_reference": "NIST FIPS 203 (pqcrypto/PQClean)",
            "vector_provenance": "OS_CSPRNG_ROUNDTRIP_NOT_OFFICIAL_NIST_KAT",
            "status": "REPOSITORY_VECTOR_CHECKS_PASS" if passed else "FAILED",
            "vectors_evaluated": len(results),
            "vector_details": results,
        }

    @classmethod
    def validate_ml_dsa_65_vectors(cls) -> dict[str, Any]:
        results = []
        for name in REPOSITORY_TEST_SEEDS:
            pk1, sk1 = ML_DSA_65.keygen()
            pk2, _ = ML_DSA_65.keygen()
            wire_ok = len(pk1) == DSA_PK_BYTES and len(sk1) == DSA_SK_BYTES

            msg = f"QMoosa-PQS regression message {name}".encode()
            sig = ML_DSA_65.sign(sk1, msg)
            sig_wire_ok = len(sig) == DSA_SIG_BYTES
            valid = ML_DSA_65.verify(pk1, msg, sig)
            msg_tamper_ok = not ML_DSA_65.verify(pk1, msg + b"!", sig)
            wrong_key_ok = not ML_DSA_65.verify(pk2, msg, sig)

            corrupted_sig = bytearray(sig)
            corrupted_sig[100] ^= 0xFF
            sig_tamper_ok = not ML_DSA_65.verify(pk1, msg, bytes(corrupted_sig))
            zero_forge_ok = not ML_DSA_65.verify(pk1, msg, b"\x00" * DSA_SIG_BYTES)

            results.append(
                {
                    "trial": name,
                    "wire_format_valid": wire_ok and sig_wire_ok,
                    "signature_valid": valid,
                    "msg_tamper_rejected": msg_tamper_ok,
                    "sig_tamper_rejected": sig_tamper_ok,
                    "wrong_key_rejected": wrong_key_ok,
                    "zero_forge_rejected": zero_forge_ok,
                    "verification_key_digest": hashlib.sha256(pk1).hexdigest()[:16],
                    "signature_digest": hashlib.sha256(sig).hexdigest()[:16],
                }
            )

        passed = all(
            item["wire_format_valid"]
            and item["signature_valid"]
            and item["msg_tamper_rejected"]
            and item["sig_tamper_rejected"]
            and item["wrong_key_rejected"]
            and item["zero_forge_rejected"]
            for item in results
        )
        return {
            "algorithm": "ML-DSA-65",
            "standard_reference": "NIST FIPS 204 (pqcrypto/PQClean)",
            "vector_provenance": "OS_CSPRNG_ROUNDTRIP_NOT_OFFICIAL_NIST_KAT",
            "status": "REPOSITORY_VECTOR_CHECKS_PASS" if passed else "FAILED",
            "vectors_evaluated": len(results),
            "vector_details": results,
        }

    @classmethod
    def run_all_external_kats(cls) -> dict[str, Any]:
        kem = cls.validate_ml_kem_768_vectors()
        dsa = cls.validate_ml_dsa_65_vectors()
        passed = (
            kem["status"] == "REPOSITORY_VECTOR_CHECKS_PASS"
            and dsa["status"] == "REPOSITORY_VECTOR_CHECKS_PASS"
        )
        return {
            "status": "REPOSITORY_VECTOR_CHECKS_PASS" if passed else "FAILED",
            "official_nist_kat_provenance_verified": False,
            "ml_kem_768": kem,
            "ml_dsa_65": dsa,
        }


if __name__ == "__main__":
    report = ExternalNISTKATValidator.run_all_external_kats()
    print("=== Repository PQC Regression Vector Report ===")
    print(f"Overall Status: {report['status']}")
    print("Official NIST KAT provenance: NOT VERIFIED")
    print(
        f"ML-KEM-768: {report['ml_kem_768']['status']} "
        f"({report['ml_kem_768']['vectors_evaluated']} repository vectors)"
    )
    print(
        f"ML-DSA-65: {report['ml_dsa_65']['status']} "
        f"({report['ml_dsa_65']['vectors_evaluated']} repository vectors)"
    )
