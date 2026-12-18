# Verifying input and receipts

The reference hash is the SHA‑256 of the approved file’s exact bytes. The proposal hash is the SHA‑256 of compact, sorted-key ASCII JSON for the validated action, without a trailing newline. The comparison receipt is compact, sorted-key ASCII JSON followed by exactly one LF. The `differences` order is operation, target, artifact, artifact_sha256. Verification reconstructs the receipt independently and compares bytes. The schema describes the shape, not the truth of a claim.

With the enclosed synthetic examples, verify a match and an intentional mismatch. Then change one byte in a copy of the receipt, supply an unrelated proposal, or give a wrong trusted reference hash. Each invalid verification should exit 3 with `UNVERIFIED`. In every successful comparison or verification, `execution_authorized` stays false.

No required dependencies beyond Python’s standard library. The test data is fictional. Do not use any of the example pins as production approval evidence.
