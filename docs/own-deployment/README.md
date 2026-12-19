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

| Input / Entrée | What it contains / Contenu |
| --- | --- |
| [`approved.json`](approved.json) · `--approved` | An approved-reference object (`schema`, `reference`) wrapping an `action` object. / Un objet de référence approuvée (`schema`, `reference`) qui contient l’objet `action`. |
| [`proposed.json`](proposed.json) · `--proposed` | The proposed action directly, with no wrapper. / L’action proposée directement, sans objet englobant. |
| `--approved-sha256` | SHA‑256 of the **original approved JSON file**, obtained separately from a trusted approval source. / SHA‑256 du **fichier JSON approuvé d’origine**, obtenu séparément auprès d’une source d’approbation de confiance. |

Both actions declare an `artifact_sha256`. That is not the approved file’s fingerprint. Do not derive the trusted fingerprint from the received proposal or from a reformatted copy of the approved file. / Les deux actions déclarent un `artifact_sha256`. Ce n’est pas l’empreinte du fichier approuvé. Ne calculez pas l’empreinte de confiance à partir de la proposition reçue ni d’une copie reformatée du fichier approuvé.

From the repo root, try the fictional pair below. For your own files, replace both paths **and** the demo fingerprint. / Depuis la racine du dépôt, essayez cette paire fictive. Pour vos fichiers, remplacez les deux chemins **et** l’empreinte de démo.

```sh
PIN=ad1787699c3f9482c5caa8f31bba6bbb308f8bb232490b6da39b41ca67a3ef78
python3 -B bosai_verify.py compare --approved docs/own-deployment/approved.json --approved-sha256 "$PIN" --proposed docs/own-deployment/proposed.json
```

**Expected / Attendu:** `MATCH`, `execution_authorized: false`. Verify checks neither the approver’s identity nor the actual artifact bytes. It neither authorizes nor blocks deployment. / Verify ne vérifie ni l’identité de l’approbateur ni les octets réels de l’artefact. Il ne bloque ni n’autorise un déploiement. Gardez les fichiers et reçus sensibles en local.

**You found a mismatch. Where would it need to stop in your pipeline?**  
**Vous avez repéré l’écart. Où faudrait-il l’arrêter dans votre pipeline ?**
