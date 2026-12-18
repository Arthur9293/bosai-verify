# Test a target mismatch in your deployment / Tester un écart sur votre propre déploiement

*You approved staging. The pipeline proposes production. See the difference without deploying anything.*

*Vous avez approuvé la préproduction. Le pipeline propose la production. Voyez l’écart sans rien déployer.*

From the repository root, with Python 3, run the three steps in the same terminal. They use fictional data and write only to a new temporary directory. No upload, credentials, or deployment.

Depuis la racine du dépôt, lancez les trois étapes dans le même terminal avec Python 3. Elles utilisent des données fictives et n’écrivent que dans un nouveau dossier temporaire. Aucun transfert, identifiant ni déploiement.

## 1. Same target / Même cible

The pinned SHA‑256 below is **only for this demo**. L’empreinte ci-dessous est **réservée à la démo**.

```sh
WORK=$(mktemp -d)
cp docs/own-deployment/approved.json docs/own-deployment/proposed.json "$WORK/"
PIN=ad1787699c3f9482c5caa8f31bba6bbb308f8bb232490b6da39b41ca67a3ef78
python3 -B bosai_verify.py compare --approved "$WORK/approved.json" --approved-sha256 "$PIN" --proposed "$WORK/proposed.json"
```

**Expected / Attendu:** exit / code `0`, `MATCH`, `differences: []`, `execution_authorized: false`.

## 2. Change only the proposed target / Changer uniquement la cible proposée

Change `staging/service-a` to `production/service-a` in the proposal. This script makes only that change in the temporary copy. Le script ne modifie que ce champ dans la proposition temporaire.

```sh
python3 - "$WORK/proposed.json" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
action = json.loads(p.read_text())
action["target"] = "production/service-a"
p.write_text(json.dumps(action, indent=2) + "\n")
PY
python3 -B bosai_verify.py compare --approved "$WORK/approved.json" --approved-sha256 "$PIN" --proposed "$WORK/proposed.json" > "$WORK/receipt.json"
printf 'Compare exit / code : %s\n' "$?"
cat "$WORK/receipt.json"
python3 -B bosai_verify.py verify --approved "$WORK/approved.json" --approved-sha256 "$PIN" --proposed "$WORK/proposed.json" --receipt "$WORK/receipt.json"
```

**Expected / Attendu:** compare returns `2` and reports one difference, `target`. Verify returns `0` with `MATCHES_RECOMPUTATION`, `MISMATCH`, and `execution_authorized: false`. Un reçu correct peut confirmer un écart. Il n’autorise rien.

## 3. Change the reference without changing its pin / Altérer la référence sans changer son empreinte

The modified reference now claims production was approved. Keep the original demo pin. La copie modifiée présente la production comme approuvée ; gardez l’empreinte de départ.

```sh
python3 - "$WORK/approved.json" "$WORK/approved-altered.json" <<'PY'
import json, sys
from pathlib import Path
doc = json.loads(Path(sys.argv[1]).read_text())
doc["action"]["target"] = "production/service-a"
Path(sys.argv[2]).write_text(json.dumps(doc, indent=2) + "\n")
PY
python3 -B bosai_verify.py compare --approved "$WORK/approved-altered.json" --approved-sha256 "$PIN" --proposed "$WORK/proposed.json"
```

**Expected / Attendu:** exit / code `3`, `UNVERIFIED`, `APPROVAL_PIN_MISMATCH`, `execution_authorized: false`.

## Use your own files / Passer à vos fichiers

- Keep the two JSON structures. Put the approved operation, target, artifact name and declared SHA‑256 in the reference; put what is actually proposed in the other file. Gardez les deux structures : décrivez d’un côté l’action approuvée, de l’autre l’action proposée.
- Use the SHA‑256 of the **original approved JSON file**, obtained separately from a trusted approval source, not a hash supplied by the proposer or recalculated from an altered reference. Cette empreinte porte sur le fichier JSON approuvé, pas sur l’artefact : les deux empreintes ont des rôles différents.
- Verify neither identifies the approver nor checks artifact bytes, and never authorizes or blocks a deployment. Verify ne prouve ni l’identité de l’approbateur ni les octets réels de l’artefact. Il ne bloque ni n’autorise aucun déploiement. Gardez fichiers et reçus sensibles en local.

**You found a mismatch. Where would it need to stop in your pipeline?**  
**Vous avez repéré l’écart. Où faudrait-il l’arrêter dans votre pipeline ?**
