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

**Five minutes, starting from zero / Cinq minutes en partant de zéro**

1. **Browser only / Navigateur uniquement:** [Try the demo (EN)](https://bosai-verify.a-zeuknguetsa.chatgpt.site/en) · [Essayer la démo (FR)](https://bosai-verify.a-zeuknguetsa.chatgpt.site/). No Git, Python or account required for this path. Ce parcours ne nécessite ni Git, ni Python, ni compte.
2. **Local / En local:** [Download the v0.1.0 source ZIP / Télécharger le ZIP source v0.1.0](https://github.com/Arthur9293/bosai-verify/archive/refs/tags/v0.1.0.zip). If you already downloaded the release ZIP, skip the download. Extract it and open a terminal in the folder containing `bosai_verify.py`. Si vous avez déjà téléchargé le ZIP de la version, inutile de le reprendre. Extrayez-le et ouvrez un terminal dans le dossier contenant `bosai_verify.py`.

   **On Mac (Finder → Terminal):** Open Terminal and type `cd` followed by a space. Drag the extracted folder containing `bosai_verify.py` from Finder into Terminal (not the ZIP or the Python file), then press Return. Paste the command block below.
   **Sur Mac (Finder → Terminal) :** Ouvrez Terminal, tapez `cd` puis un espace. Glissez depuis le Finder le dossier décompressé qui contient `bosai_verify.py` (ni le ZIP ni le fichier Python), puis appuyez sur Entrée. Collez le bloc de commandes ci-dessous.

If you prefer Git / Si vous préférez Git :

```sh
git clone https://github.com/Arthur9293/bosai-verify.git
cd bosai-verify
git checkout --detach v0.1.0
```

The README in the v0.1.0 ZIP is frozen at release time. If it points to an earlier download, skip that step and use the local commands below. This [guide on main](https://github.com/Arthur9293/bosai-verify/blob/main/README.md) is the current copy. Le README dans le ZIP v0.1.0 est figé. S’il indique un téléchargement antérieur, ignorez cette étape et lancez les commandes locales ci-dessous. Le [guide sur main](https://github.com/Arthur9293/bosai-verify/blob/main/README.md) est la version à jour.

With Python 3 available (`python3 --version`), paste this block into Bash or Zsh from the folder above. It needs no package install, account, model, key or network once the source is on disk. Node.js is optional and only needed for the separate explanation parity test below.

Si Python 3 est disponible (`python3 --version`), collez ce bloc dans Bash ou Zsh depuis le dossier ci-dessus. Une fois la source téléchargée, aucun paquet, compte, modèle, clé ni réseau n’est nécessaire. Node.js est facultatif et sert uniquement au test de parité des explications ci-dessous.

```sh
(
  set -e
  PIN=$(awk '{print $1; exit}' fixtures/DEMO-REFERENCE.sha256)
  RECEIPT=$(mktemp "${TMPDIR:-/tmp}/bosai-verify-receipt.XXXXXXXX")
  rc=0
  python3 -B bosai_verify.py compare --approved fixtures/approved.json --approved-sha256 "$PIN" --proposed fixtures/proposed-mismatch.json > "$RECEIPT" || rc=$?
  printf 'compare exit: %s (expected / attendu: 2)\n' "$rc"
  [ "$rc" -eq 2 ]
  cat "$RECEIPT"
  python3 -B bosai_verify.py verify --approved fixtures/approved.json --approved-sha256 "$PIN" --proposed fixtures/proposed-mismatch.json --receipt "$RECEIPT"
  printf 'receipt / reçu: %s\n' "$RECEIPT"
)
```

The first JSON shows `decision: MISMATCH`, reference `archive-intake-illustration`, and the target change from `validation/box-017` to `live/box-017`. The second JSON reports `verification: MATCHES_RECOMPUTATION`, `decision: MISMATCH`, and `execution_authorized: false`. Exit 2 is expected for this comparison and does not skip verification. A valid receipt can describe a mismatch; even `MATCH` is not approval. To try `MATCH`, use `fixtures/proposed-match.json` in both commands: the comparison should exit 0 instead of 2 (also change the expected status in the block).

Le premier JSON affiche `decision: MISMATCH`, la référence `archive-intake-illustration` et le passage de `validation/box-017` à `live/box-017`. Le second affiche `verification: MATCHES_RECOMPUTATION`, `decision: MISMATCH` et `execution_authorized: false`. Le code 2 est attendu pour la comparaison et n’empêche pas la vérification. Un reçu valide peut attester un écart ; même `MATCH` ne vaut pas autorisation. Pour essayer `MATCH`, utilisez `fixtures/proposed-match.json` dans les deux commandes : la comparaison doit sortir avec 0 plutôt que 2 (adaptez aussi le code attendu dans le bloc).

**Next, try your own local files / Ensuite, essayez vos fichiers locaux.** Use the [deployment example](docs/own-deployment/README.md) as a template. Replace the included examples with your own approved/proposed JSON files, and use the exact approved file’s SHA‑256 from a separate trusted source, not the demo fingerprint. Review the differences and make any approval decision separately; Verify is advisory and never deploys. Utilisez l’[exemple de déploiement](docs/own-deployment/README.md) comme modèle. Utilisez vos propres fichiers JSON et l’empreinte SHA‑256 du fichier de référence exact, obtenue par un canal de confiance distinct. Examinez les écarts et prenez toute décision d’approbation séparément : Verify conseille et ne déploie rien.

### Explain the same verdict / Expliquer le même verdict

Recreate the example fingerprint and use the same inputs to print the reason and recommended human decision in your language. The separate JSON result contains the same `review_note` as the local browser interface. It does not replace the receipt or grant authorization.

Avec les mêmes entrées, la commande affiche le motif et la prochaine décision humaine recommandée. Le résultat JSON contient la même note de revue (`review_note`) que l’interface locale. Il ne remplace pas le reçu et ne donne aucune autorisation.

```sh
PIN=$(awk '{print $1; exit}' fixtures/DEMO-REFERENCE.sha256)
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

### Automated check / Contrôle automatique

The [read-only GitHub Actions workflow](https://github.com/Arthur9293/bosai-verify/actions/workflows/verify-read-only.yml) checks the checksum manifest, runs the existing tests, and recomputes the published first-real-use receipt on pull requests targeting `main`. A passing check does not authorize an action.

Le [workflow GitHub Actions en lecture seule](https://github.com/Arthur9293/bosai-verify/actions/workflows/verify-read-only.yml) contrôle le manifeste d’empreintes, les tests existants et le recalcul du reçu de premier usage réel pour les pull requests vers `main`. Un contrôle réussi n’autorise aucune action.

## Share test feedback / Partager un retour de test

**[Contribute / Contribuer](CONTRIBUTING.md)**: try Verify on Linux, propose a small improvement and get feedback on your pull request. Essayez Verify sur Linux, proposez une petite amélioration et échangez sur votre pull request.


[Tell us where you got stuck or what worked / Dites-nous où vous avez hésité ou ce qui a fonctionné](https://github.com/Arthur9293/bosai-verify/issues/new?template=test-feedback.yml). This GitHub issue is public and requires sign-in; keep real files and receipts on your machine. Ce ticket GitHub est public et nécessite une connexion ; gardez les fichiers et reçus réels sur votre machine.

## What this proves / Limites

For a real workflow, obtain the approved file’s SHA‑256 from a separate trusted source, not from whoever supplied the proposal. This tool does not verify approver identity, sign approvals, check revocation, attest the actual artifact bytes, or enforce policy on an external executor. Receipts copy the fields they compare; treat those fields and the resulting receipts with the same confidentiality. There are no model or network calls and no execution adapter.

See [receipt format](receipt.schema.json), [verification notes](VERIFY.md), [license](LICENSE) and [notice](NOTICE).
