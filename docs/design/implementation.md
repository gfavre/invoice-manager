# Intégration dans le code

État de la branche `feat/redesign`. Tout reste sur la pile existante : templates Django,
Bootstrap 4.6 / SB Admin 2, jQuery, Chart.js 2.9, SCSS compilé par gulp. Aucun nouveau
framework, aucune nouvelle dépendance.

## 1. Principe

La palette précédente était déjà centralisée dans `_tokens.scss` et reprise par chaque
partial (`$nav-*`, `$client-*`…). La refonte **garde les noms de variables** et change
leurs valeurs : l’essentiel de l’interface suit sans toucher aux partials. Les nouveaux
éléments (statuts, logo, ligne de découpe) ont leurs propres partials.

## 2. Correspondance des tokens

| Token | Avant | Après | Rôle |
| --- | --- | --- | --- |
| `$ink` | `#15233b` | `#142033` | Texte fort, actions |
| `$text` | `#2c3a50` | `#2a3445` | Texte courant |
| `$muted` | `#66738a` | `#4a5363` | Texte secondaire (AA à toute taille) |
| `$faint` | `#98a3b3` | `#7a818c` | Décoratif seulement |
| `$line` | `#e2e7ef` | `#e6e4dd` | Filets |
| `$line-soft` | `#eef1f6` | `#efede7` | Filets légers |
| `$canvas` | `#f4f5f7` | `#f1f0eb` (`$concrete`) | Fond « béton » |
| `$surface` | `#fff` | `#fff` (`$paper`) | Panneaux |
| `$accent` | `#2d5be3` | `#142033` (= `$ink`) | Actions à l’encre |
| `$accent-strong` | `#1f46bf` | `#2c3a52` | Survol |
| `$accent-soft` | `#e8eefd` | `#e6e9ee` | Sélection |
| `$swiss-red` | `#e2001a` | `#e2001a` (=) | Marque, retards |
| `$danger` | `#c8102e` | `#b8001a` | Texte rouge |
| `$success` | `#1f8a5b` | `#17573f` (+ `$fir` `#1f6b4e`) | Payé |
| `$warning` | `#b26a00` | `#5e3f08` (+ `$apricot` `#f2b04a`) | En attente |
| `$font-family` | Hanken Grotesk | Inter (+ Inter Tight, JetBrains Mono) | |
| `$radius` / `$radius-sm` | 0.7rem / 0.45rem | 10px / 6px (+ `$radius-xs` 3px) | |
| `$shadow` | ombre douce | `none` | Pas d’ombre sur les panneaux |

Nouveaux tokens : `$concrete`, `$paper`, `$fir`, `$apricot`, `$line-strong`,
`$warning-soft`, `$warning-line`, `$font-family-display`, `$font-family-mono`,
`$space-1`…`$space-8`, `$radius-xs`, `$control-height`, `$focus-ring`, et les variables CSS
`--swiss-red`, `--apricot`, `--chart-line`, `--chart-fill`, `--chart-compare`.

Les couleurs codées en dur des partials (gris bleutés de la liste des factures, des
clients, de la navigation, etc.) ont été converties vers leurs équivalents chauds
(même clarté, teinte béton ou encre), ce qui garde les contrastes existants.

## 3. Fichiers

### SCSS (`beyondtheadmin/static/sass/`)

| Fichier | Changement |
| --- | --- |
| `_tokens.scss` | Nouvelle palette, typographie, espacements, rayons, focus |
| `_status.scss` | **Nouveau** — mixins et classes `.status--*` des badges de statut |
| `_coupon.scss` | **Nouveau** — logo (`.brand`), ligne de découpe (`.perforation`), `.mono` |
| `_base.scss` | Titres Inter Tight, liens encre, focus global, boutons 44 px, champs, réduction du mouvement |
| `_app-nav.scss` | Barre latérale sur béton, entrée active sur papier + carré rouge, cibles 44 px |
| `_invoice-list.scss` | Badges de statut délégués à `_status.scss`, teintes réchauffées |
| `_overview.scss` | Barre « à encaisser » rouge / abricot, montants en Inter Tight |
| autres partials | Teintes réchauffées |
| `project.scss` | Imports `status` et `coupon`, restes de bleu SB Admin remplacés |

### Gabarits

| Fichier | Changement |
| --- | --- |
| `templates/base-base.html` | Polices Inter / Inter Tight / JetBrains Mono, favicon SVG, `theme-color`, titre par défaut « mes factures » |
| `templates/base.html` | Logo « mes factures » (barre latérale et barre mobile) |
| `templates/partials/brand.html` | **Nouveau** — le logo inline |
| `dashboard/dashboard.html` | Ligne de découpe, badge « En retard » visible aussi sur mobile, badge brouillon |
| `companies/detail.html` | « Factures ouvertes » avant le chiffre d’affaires, IBAN en mono |

### JavaScript

| Fichier | Changement |
| --- | --- |
| `static/js/dashboard.js` | Courbe : ligne encre, aire abricot unie (plus de dégradé), animation coupée en mouvement réduit |

### Images

`static/images/brand/*.svg` (nouveau) et `static/images/favicons/*` (régénérés).

## 3 bis. Assistant de création d’entreprise (`companies_app`, Vue)

- Création : quatre étapes ; adresse, NPA et localité obligatoires ; recherche au registre
  du commerce avec libellé ; téléphones et site repliés ; « Enregistrer et créer ma première
  facture » après l’étape paiement (les étapes 3 et 4 gardent leurs valeurs par défaut).
- Modification : les quatre sections sur une seule page, chacune avec « Enregistrer ».
- IBAN : somme de contrôle vérifiée côté serveur (`companies/utils/iban.py`), marquage
  immédiat, retour arrière jamais bloqué (valeurs gardées sans être enregistrées).
- Pays : `src/countries.js` (noms fr / de / en / it issus du CLDR), `CountrySelect.vue`.
- Entreprise incomplète : `Company.is_complete` (adresse + IBAN), signalée dans la
  navigation, sur le tableau de bord et sur la page entreprise
  (`companies/_incomplete_notice.html`).
- Styles : `_company-wizard.scss`, limités à `.company-wizard`.

## 3 ter. Connexion et inscription

- `templates/account/base-auth.html` : panneau encre (logo inversé, illustration, signature,
  trois arguments) + carte de formulaire. `login.html`, `signup.html` (via
  `base-register.html`) et les pages de mot de passe oublié l’utilisent.
- Illustration : `templates/partials/login-illustration.html`, SVG inline (une QR-facture,
  le récépissé détaché, le sceau vert « payée »). Inline pour profiter des polices de la page.
- Styles : `_auth.scss`. La photo de billets en euros est supprimée.

## 4. Non modifié — volontairement

- **`invoices/templates/invoices/detail.html`** : c’est le document facture (écran et PDF
  Playwright, QR-facture). Il ne charge pas `project.css` et n’est pas touché : **le rendu
  des factures ne change pas.**
- Les apps Vue (`invoices_app`, `companies_app`, `clients_app`) : leurs styles compilés
  sont commités ; elles héritent des polices et des couleurs globales là où elles utilisent
  Bootstrap, mais leurs propres styles n’ont pas été retravaillés (voir § 5).
- Les modèles et la logique métier : aucun changement (règle « pas d’UI dans les modèles »).
- Aucune nouvelle chaîne à traduire : les badges réutilisent les libellés existants
  (« Overdue », `get_status_display`). Le nom « mes factures » est un nom propre, non
  traduit.

## 5. Prochaines étapes

1. **Page de détail d’une facture dans le back-office** : les maquettes montrent l’aperçu
   du document à gauche, l’historique et les actions à droite, avec le bandeau « document
   envoyé, donc verrouillé ». Aujourd’hui la même vue sert de document et de page ; il faut
   une page back-office distincte qui **inclut** l’aperçu sans en modifier le rendu
   (iframe vers le PDF ou la vue document existante). À valider avant de toucher aux URLs.
2. **Page d’envoi par email** (`send.html`, `send-reminder.html`) et **confirmations**
   (`confirm_*.html`) : les passer en panneaux, bouton primaire unique.
3. **Éditeurs Vue** (factures, entreprises, clients) : reprendre les tokens dans leurs
   styles (variables CSS déjà exposées), rebuild et commit des fichiers compilés.
4. **Microcopie** : « Tout est encaissé. » à la place de « Everything has been paid. » —
   nouvelles chaînes à traduire en fr / de (`makemessages`, `compilemessages`).
5. **Liste des clients** : badge « En retard » par client avec la classe `.status`.
6. Supprimer `sb-admin-2.css` à terme : il ne sert plus qu’à quelques utilitaires.

## 6. Compiler

```sh
npx gulp styles    # SCSS → static/css/project(.min).css
npx gulp scripts   # JS → *.min.js
npm run test:ui    # tests frontend (node --test)
```
