# How BOSAI used Verify before a real push / Comment BOSAI a utilisé Verify avant un vrai push

**On 19 December 2026, BOSAI used Verify before pushing a two-file documentation change.** The founder approved the target branch, base commit and exact package separately. The proposal was reconstructed from the Git commit about to be pushed. Verify returned `MATCH`, and the receipt was recomputed before the authorized push. Only `README.md` and `SHA256SUMS` changed in the [public commit `6b85096`](https://github.com/Arthur9293/bosai-verify/commit/6b85096992d61679a2e8316c5d7fc3066bcc3191).

**Le 19 décembre 2026, BOSAI a utilisé Verify avant de publier une modification de documentation.** Le fondateur avait approuvé séparément la branche cible, le commit de départ et les octets du paquet. La proposition a été reconstruite depuis le commit prêt à partir. Verify a indiqué `MATCH` et le reçu a été recalculé avant le push autorisé. Seuls le README et le manifeste ont changé.

## Reproduce the receipt / Rejouer le reçu

Use Python 3 from the repository root. This command works offline; it does not push or deploy. / Depuis la racine du dépôt, lancez cette commande hors ligne. Elle ne pousse et ne déploie rien.

```sh
D=docs/first-real-use
PIN=f28f7d314c0d443350f5f0a09c560edf9a23bdd63d84bffa720ecb5845cb9af7
python3 -B bosai_verify.py verify --approved "$D/approved.json" --approved-sha256 "$PIN" --proposed "$D/proposed.json" --receipt "$D/receipt.json"
```

Expected / Attendu: `MATCHES_RECOMPUTATION`, `decision: MATCH`, `execution_authorized: false`.

The public files reproduce the comparison receipt. The commit link lets you inspect the change that landed. This is BOSAI's own usage record, not independent proof of who approved the push or when the check ran. The internal approval and operation log are not published. The fingerprint here is a replay input; in your workflow, obtain it independently via a trusted channel. Verify recommends; it does not authorize or block a push.

Les fichiers publics permettent de recalculer le reçu. Le lien du commit permet de vérifier ce qui a changé sur GitHub. C’est un retour d’usage de BOSAI, pas une preuve indépendante de l’identité de l’approbateur ni de l’heure du contrôle. Le message d’approbation et le journal interne restent privés. L’empreinte ci-dessus sert au rejeu ; dans votre workflow, obtenez-la par un canal de confiance distinct. Verify recommande, sans autoriser ni bloquer un push.
