"""BOSAI Verify offline preview. Compares documents; never executes an action."""
import argparse
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path

LIMIT = 16_384
ACTION = "bosai.verify.action.v0"
APPROVAL = "bosai.verify.approved-reference.v0"
RECEIPT = "bosai.verify.comparison-receipt.v0"
FIELDS = ("operation", "target", "artifact", "artifact_sha256")
DIGEST = re.compile(r"[a-f0-9]{64}", re.ASCII)
LABEL = re.compile(r"[a-z0-9][a-z0-9._:/-]{0,95}", re.ASCII)
REFERENCE = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}", re.ASCII)


class Unverified(Exception):
    pass


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Unverified("DUPLICATE_FIELD")
        result[key] = value
    return result


def read_limited(name):
    try:
        p = Path(name)
        if not p.is_file():
            raise Unverified("INPUT_MISSING_OR_NOT_REGULAR")
        with p.open("rb") as source:
            data = source.read(LIMIT + 1)
    except OSError as err:
        raise Unverified("INPUT_UNREADABLE") from err
    if not data or len(data) > LIMIT:
        raise Unverified("INPUT_SIZE")
    return data


def decode(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
    except (UnicodeError, ValueError, RecursionError) as err:
        raise Unverified("INPUT_JSON_INVALID") from err


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def action(obj):
    if not isinstance(obj, dict) or set(obj) != {"schema", *FIELDS} or obj["schema"] != ACTION:
        raise Unverified("ACTION_SCHEMA")
    for field in FIELDS:
        pattern = DIGEST if field == "artifact_sha256" else LABEL
        if not isinstance(obj[field], str) or not pattern.fullmatch(obj[field]):
            raise Unverified("ACTION_FIELD_FORMAT")
    return obj


def compare(approval_raw, approved_pin, proposed_raw):
    if not isinstance(approved_pin, str) or not DIGEST.fullmatch(approved_pin):
        raise Unverified("APPROVAL_PIN_REQUIRED")
    observed_pin = sha(approval_raw)
    if not hmac.compare_digest(observed_pin, approved_pin):
        raise Unverified("APPROVAL_PIN_MISMATCH")
    approved_doc = decode(approval_raw)
    if not isinstance(approved_doc, dict) or set(approved_doc) != {"schema", "reference", "action"} or (
        approved_doc["schema"] != APPROVAL
        or not isinstance(approved_doc["reference"], str)
        or not REFERENCE.fullmatch(approved_doc["reference"])
    ):
        raise Unverified("APPROVAL_SCHEMA")
    expected = action(approved_doc["action"])
    proposed = action(decode(proposed_raw))
    changes = [
        {"field": key, "approved": expected[key], "proposed": proposed[key]}
        for key in FIELDS if expected[key] != proposed[key]
    ]
    return {
        "schema": RECEIPT,
        "reference": approved_doc["reference"],
        "approval_sha256": observed_pin,
        "proposed_action_sha256": sha(encode(proposed)),
        "approved": expected,
        "proposed": proposed,
        "differences": changes,
        "decision": "MISMATCH" if changes else "MATCH",
        "execution_authorized": False,
    }


def emit(obj):
    sys.stdout.buffer.write(encode(obj) + b"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    for name in ("compare", "verify"):
        command = modes.add_parser(name)
        command.add_argument("--approved", required=True, help="Local approved-reference document")
        command.add_argument("--approved-sha256", required=True, help="Trusted pin for the raw approved file")
        command.add_argument("--proposed", required=True, help="Local proposed action document")
        if name == "verify":
            command.add_argument("--receipt", required=True, help="Local comparison receipt")
    args = parser.parse_args()
    try:
        rebuilt = compare(read_limited(args.approved), args.approved_sha256,
                          read_limited(args.proposed))
        if args.command == "compare":
            emit(rebuilt)
            return 0 if rebuilt["decision"] == "MATCH" else 2
        # The receipt is canonical ASCII JSON and exactly one trailing LF.
        # Byte equality rejects duplicate fields, type substitutions, altered
        # displays and extra fields without interpreting untrusted receipt fields.
        if not hmac.compare_digest(read_limited(args.receipt), encode(rebuilt) + b"\n"):
            raise Unverified("RECEIPT_MISMATCH")
        emit({"verification": "MATCHES_RECOMPUTATION", "decision": rebuilt["decision"],
              "reference": rebuilt["reference"], "execution_authorized": False})
        return 0
    except Unverified as err:
        emit({"verification": "UNVERIFIED", "reason": str(err), "execution_authorized": False})
        return 3


if __name__ == "__main__":
    sys.exit(main())
