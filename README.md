# BOSAI Verify

Compare a proposed action with an approved reference, see exactly what changed, and verify the receipt offline. This tool compares documents. It never authorizes or executes an action.

Comparez l’action proposée à la référence approuvée, voyez précisément ce qui a changé et vérifiez le reçu hors ligne. Cet outil compare des documents : il n’autorise ni n’exécute d’action.

## Choose how to try it / Choisir son parcours

- **[Try the browser demo (EN)](https://bosai-verify.a-zeuknguetsa.chatgpt.site/en) · [Essayer la démo (FR)](https://bosai-verify.a-zeuknguetsa.chatgpt.site/)**. No account or terminal. Change the proposed target in a synthetic example, recompute the receipt in your browser, then download the files to reproduce the verdict with the CLI. Sans compte ni Terminal : changez la cible proposée dans un exemple factice, recalculez le reçu dans le navigateur, puis téléchargez les fichiers pour reproduire le verdict avec la CLI.
- **[Reproduce locally with Python / Reproduire localement avec Python](#quick-start--démarrage)**. Use the included example files to compute and verify the receipt yourself. Recalculez et vérifiez le reçu avec les fichiers d’exemple fournis.

- **[Test your own deployment target / Tester un écart sur votre déploiement](docs/own-deployment/README.md)**. Compare a match, a target change, and an altered reference locally. Comparez les trois cas, sans déployer.

- **[See how BOSAI used Verify before a real push / Voir comment BOSAI a utilisé Verify avant un vrai push](docs/first-real-use/README.md)**. Reproduce the actual comparison receipt offline. Rejouez le reçu réel hors ligne.

**Expected / Attendu:** Target mismatch → receipt verified → no action authorized.
Écart de cible → reçu vérifié → aucune action autorisée.

## Use your own files in a browser / Tester vos fichiers dans un navigateur

From the repository root, run `python3 -B tools/local-ui/verify_local.py`. Open the printed `127.0.0.1` address, then choose the approved and proposed JSON files. Use the [existing templates](docs/own-deployment/README.md) and supply the SHA-256 fingerprint of the exact approved file from a trusted source. The UI uses the same verifier as the CLI; download the receipt if needed. No external service or deployment is involved. Stop the local process with Ctrl+C.

Depuis la racine du dépôt, lancez `python3 -B tools/local-ui/verify_local.py` et ouvrez l’adresse locale affichée. Sélectionnez les deux fichiers JSON et saisissez l’empreinte obtenue par un canal de confiance. La comparaison et le reçu restent sur votre machine. Arrêtez le processus avec Ctrl+C.

Open **Why this verdict? / Pourquoi ce verdict ?** after a result. The view names the evidence, the reason and the recommended next human action. You can export a separate JSON review note. It is not the comparison receipt and grants no authorization.

Après un verdict, ouvrez **Pourquoi ce verdict ?** pour voir la preuve, le motif et la prochaine décision humaine recommandée. La note de revue JSON est distincte du reçu : elle n’autorise aucune action.

## Quick start / Démarrage

Use an existing Python 3 interpreter and open a terminal in this directory. No installation, account, model, key, or network is needed. The included reference hash is for the synthetic example only.

First, make the CLI show the target mismatch and save its receipt. Exit code 2 is expected for this example:

```sh
PIN=$(awk '{print $1; exit}' fixtures/DEMO-REFERENCE.sha256)
python3 -B bosai_verify.py compare --approved fixtures/approved.json --approved-sha256 "$PIN" --proposed fixtures/proposed-mismatch.json > receipt.json
```

Then verify the receipt by recomputing it from the same reference and proposal:

```sh
python3 -B bosai_verify.py verify --approved fixtures/approved.json --approved-sha256 "$PIN" --proposed fixtures/proposed-mismatch.json --receipt receipt.json
```

The expected result is verification success with decision `MISMATCH`, reference `archive-intake-illustration` and `execution_authorized: false`. In the first receipt, the `target` field changes from `validation/box-017` to `live/box-017`. Repeat the two steps with `fixtures/proposed-match.json` in both commands to see `MATCH`. Neither result authorizes execution.

La première commande indique l’écart de cible et écrit le reçu ; le code de sortie 2 est attendu. La seconde valide les octets du reçu par recalcul, mais son verdict reste `MISMATCH`. Un reçu valide peut attester un écart.

### Explain the same verdict / Expliquer le même verdict

Use the same inputs to print the reason and recommended human decision in your language. The separate JSON result contains the same `review_note` as the local browser interface. It does not replace the receipt or grant authorization.

Avec les mêmes entrées, la commande affiche le motif et la prochaine décision humaine recommandée. Le résultat JSON contient la même note de revue (`review_note`) que l’interface locale. Il ne remplace pas le reçu et ne donne aucune autorisation.

```sh
python3 -B bosai_verify.py explain --approved fixtures/approved.json --approved-sha256 "$PIN" --proposed fixtures/proposed-mismatch.json --lang fr
```

With this example, expect `TARGET_CHANGED` and exit code 2. Verify recommends not reusing the reference approval and asking for fresh approval if the new target is intended. Use `--lang en` for English.

## Exit codes / Codes de sortie

| Command | 0 | 2 | 3 |
| --- | --- | --- | --- |
| compare / explain | MATCH | MISMATCH | UNVERIFIED |
| verify | Receipt reproduced; inspect the decision | Invalid CLI arguments | UNVERIFIED |

Invalid arguments use the interpreter’s argparse convention (exit 2) and produce no receipt.

## Replay the local tests / Rejouer les tests locaux

Use an existing Python 3 interpreter from the repository root:

```sh
python3 -B -m unittest discover -s tests -v
```

To also check the localhost interface and verify that the terminal gives the same explanations and recommendations in English and French, run both standalone tests. The first uses Python 3; the second uses Node.js and Python 3, with no npm install. These tests are separate from the public site checks.

Pour tester aussi l’interface locale et vérifier que le terminal donne les mêmes explications et recommandations en français et en anglais, lancez ces deux tests séparés. Le premier utilise Python 3 ; le second utilise Node.js et Python 3, sans installation npm. Ils ne testent pas le site public.

```sh
python3 -B tools/local-ui/test_local_ui.py
node tools/local-ui/test_explanation.cjs
```

The tests use only the included synthetic examples and isolated temporary files. They exercise the command-line entry point, including changed targets, missing or altered evidence, and deterministic receipts. No account, external dependency, model or network is needed. A passing run verifies the comparison behavior, not an external effect or an execution gate.

Les tests utilisent uniquement les exemples factices inclus et des fichiers temporaires isolés. Ils vérifient la comparaison et les reçus, pas l’exécution ni le blocage d’une action réelle.

## What this proves / Limites

For a real workflow, obtain the approved file’s SHA‑256 from a separate trusted source, not from whoever supplied the proposal. This tool does not verify approver identity, sign approvals, check revocation, attest the actual artifact bytes, or enforce policy on an external executor. Receipts copy the fields they compare; treat those fields and the resulting receipts with the same confidentiality. There are no model or network calls and no execution adapter.

See [receipt format](receipt.schema.json), [verification notes](VERIFY.md), [license](LICENSE) and [notice](NOTICE).
