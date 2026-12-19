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


EXPLANATION_TEXT = {
    "fr": {
        "MATCH_NO_AUTHORIZATION": [
            "Aucun écart sur les champs comparés.",
            "Gardez le reçu. Si une exécution est prévue, vérifiez l’autorisation réelle dans votre workflow."
        ],
        "TARGET_CHANGED": [
            "Seule la cible déclarée a changé.",
            "Ne réutilisez pas cette approbation. Si la nouvelle cible est voulue, demandez une nouvelle approbation pour cette version et cette cible."
        ],
        "ACTION_CHANGED": [
            "Un ou plusieurs champs de l’action déclarée ont changé.",
            "Relisez les champs modifiés. Si l’action proposée est voulue, demandez une approbation qui couvre exactement cette action."
        ],
        "UNVERIFIED_REFERENCE": [
            "L’empreinte de la référence manque, a un format invalide ou ne correspond pas au fichier.",
            "Récupérez le fichier et son empreinte auprès du canal de confiance avant de conclure."
        ],
        "UNVERIFIED_INPUT": [
            "Une entrée n’a pas pu être lue ou ne respecte pas le format attendu.",
            "Corrigez le fichier indiqué par le code de refus ; ne traitez pas ce résultat comme un verdict de correspondance."
        ]
    },
    "en": {
        "MATCH_NO_AUTHORIZATION": [
            "No difference in the compared fields.",
            "Keep the receipt. If you plan to execute, confirm actual authorization in your workflow."
        ],
        "TARGET_CHANGED": [
            "Only the declared target changed.",
            "Do not reuse this approval. If the new target is intended, request fresh approval for this exact version and target."
        ],
        "ACTION_CHANGED": [
            "One or more declared action fields changed.",
            "Review the changed fields. If the proposal is intended, request approval for that exact action."
        ],
        "UNVERIFIED_REFERENCE": [
            "The reference fingerprint is missing, invalid, or does not match the file.",
            "Retrieve the file and fingerprint from the trusted channel before drawing a conclusion."
        ],
        "UNVERIFIED_INPUT": [
            "An input could not be read or did not match the required format.",
            "Fix the file indicated by the refusal code. Do not treat this as a match verdict."
        ]
    }
}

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


def explain_result(result, language):
    """Explain a result of this invocation's compare, not an external receipt."""
    decision = result.get("decision", "UNVERIFIED")
    reason = result.get("reason")
    fields = [change["field"] for change in result.get("differences", [])]
    if decision == "MATCH":
        rule = "MATCH_NO_AUTHORIZATION"
    elif decision == "MISMATCH":
        rule = "TARGET_CHANGED" if fields == ["target"] else "ACTION_CHANGED"
    else:
        rule = ("UNVERIFIED_REFERENCE" if reason.startswith("APPROVAL_PIN_")
                else "UNVERIFIED_INPUT")
    valid = decision != "UNVERIFIED"
    note = {
        "schema": "bosai.verify.review-note.v0",
        "rule": rule,
        "decision": decision,
        "reference": result["reference"] if valid else None,
        "approval_fingerprint": result["approval_sha256"] if valid else None,
        "proposal_fingerprint": result["proposed_action_sha256"] if valid else None,
        "differences": result["differences"] if valid else [],
        "reference_basis": ("MATCHES_SUPPLIED_FINGERPRINT" if valid
                            else "NO_ACCEPTED_COMPARISON"),
        "source_reason": reason,
        "execution_authorized": False,
    }
    explanation, recommendation = EXPLANATION_TEXT[language][rule]
    return {"review_note": note, "explanation": explanation,
            "recommendation": recommendation, "language": language}


def emit(obj):
    sys.stdout.buffer.write(encode(obj) + b"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    for name in ("compare", "verify", "explain"):
        command = modes.add_parser(name)
        command.add_argument("--approved", required=True, help="Local approved-reference document")
        command.add_argument("--approved-sha256", required=True, help="Trusted pin for the raw approved file")
        command.add_argument("--proposed", required=True, help="Local proposed action document")
        if name == "verify":
            command.add_argument("--receipt", required=True, help="Local comparison receipt")
        elif name == "explain":
            command.add_argument("--lang", choices=("en", "fr"), default="en",
                                 help="Language of the explanation and recommendation")
    args = parser.parse_args()
    try:
        rebuilt = compare(read_limited(args.approved), args.approved_sha256,
                          read_limited(args.proposed))
        if args.command in ("compare", "explain"):
            emit(explain_result(rebuilt, args.lang) if args.command == "explain" else rebuilt)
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
        failure = {"verification": "UNVERIFIED", "reason": str(err),
                   "execution_authorized": False}
        emit(explain_result(failure, args.lang) if args.command == "explain" else failure)
        return 3


if __name__ == "__main__":
    sys.exit(main())
