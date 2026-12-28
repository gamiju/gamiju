# Gamiju — Réponses 90+ (Classique • Édition Away • Extension Coupe du Monde)

Application web mobile-first unifiée réunissant les **3 jeux 90+** (**216 thèmes** / **6 468 réponses** nettoyées et synchronisées), avec couleur dédiée par édition :

- **90+ Classique** — Orange Gamiju (`#FF9F1C`) — 120 thèmes — ancre `#/90-plus`
- **90+ Édition Away** — Bleu Roi (`#2563EB`) — 75 thèmes (Passeur / Dribbleur / Buteur) — ancre `#/away`
- **Extension Coupe du Monde** — Rouge (`#DC2626`) — 21 thèmes — ancre `#/cdm`

## Contenu du dépôt public

- `index.html` : version publique joueurs (zéro accès admin, zéro export, logos officiels GAMIJU + 90+, minuteur modulable, formulaire *Signaler un oubli* relié à `contact@gamiju.com`).
- `reponses_gamiju_clean.json` : base de données maître des 3 éditions, chargée automatiquement par `index.html`.
- `scripts/factcheck_90plus.py` : double fact-checking (Wikidata + Wikipedia FR) sans dépendance externe.
- `.github/workflows/factcheck.yml` : contrôle hebdomadaire avec ouverture automatique d'une Pull Request (validation en 1 clic).

> **Sécurité :** ne déposez jamais `admin.html` dans ce dépôt public. Gardez-le en local sur votre ordinateur.

## Redirections Shopify des 3 QR codes imprimés

Dans **Shopify → Boutique en ligne → Navigation → Redirections d'URL** (après avoir dépublié/renommé les anciens blogs) :

| Boîte / Édition | Ancienne URL QR | Nouvelle URL cible |
| :--- | :--- | :--- |
| **90+ Classique** | `/blogs/infos` | `https://reponses.gamiju.com/#/90-plus` |
| **90+ Édition Away** | `/blogs/reponses-90-away` | `https://reponses.gamiju.com/#/away` |
| **Extension Coupe du Monde** | `/blogs/reponses-extension` | `https://reponses.gamiju.com/#/cdm` |
