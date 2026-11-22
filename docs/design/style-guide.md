# Guide de style — mes factures

Référence pour concevoir et intégrer l’interface du back-office. Les valeurs vivent dans
`beyondtheadmin/static/sass/_tokens.scss` ; ce guide en explique l’usage. Pour l’intention
et les justifications, voir [direction.md](direction.md).

> Ce guide ne s’applique pas au document facture (`invoices/detail.html` et son PDF),
> qui garde son apparence actuelle.

---

## 1. Couleurs

### 1.1 Palette

| Nom | Hex | Token | Rôle | Contraste sur blanc |
| --- | --- | --- | --- | --- |
| Encre | `#142033` | `$ink`, `$accent` | Texte fort, titres, actions principales, contour du focus | 16:1 |
| Béton | `#F1F0EB` | `$concrete`, `$canvas` | Fond de l’application, barre latérale | — |
| Papier | `#FFFFFF` | `$paper`, `$surface` | Panneaux, menus, champs | — |
| Rouge | `#E2001A` | `$swiss-red` | Marque, aplat « en retard », barre « en retard » | 4,9:1 |
| Sapin | `#1F6B4E` | `$fir` | Payé, IBAN vérifié, Zefix confirmé | 6,4:1 |
| Abricot | `#F2B04A` | `$apricot` | En attente, halo du focus, aire du graphique | 1,9:1 (jamais pour du texte) |

### 1.2 Rôles dérivés

| Token | Hex | Usage |
| --- | --- | --- |
| `$text` | `#2A3445` | Texte courant |
| `$muted` | `#4A5363` | Texte secondaire, libellés — 7,7:1, donc lisible à toute taille |
| `$faint` | `#7A818C` | **Décoratif uniquement** : contours pointillés, bordures de champs désactivés |
| `$line` | `#E6E4DD` | Filets de tableau, bordures de panneaux |
| `$line-soft` | `#EFEDE7` | Filets entre lignes, survol discret |
| `$line-strong` | `#DCDAD2` | Bordures de champs et de menus |
| `$accent-strong` | `#2C3A52` | Survol des boutons encre |
| `$accent-soft` | `#E6E9EE` | Sélection, mise en avant discrète |
| `$danger` | `#B8001A` | Texte rouge sur blanc (5,9:1) — le rouge suisse est réservé aux aplats |
| `$danger-soft` | `#FDE8EA` | Fond d’alerte d’erreur |
| `$success` | `#17573F` | Texte vert sur `$success-soft` |
| `$success-soft` | `#E2EFE8` | Fond du badge « payée » |
| `$warning` | `#5E3F08` | Texte brun sur `$warning-soft` |
| `$warning-soft` | `#FDF1DC` | Fond du badge « envoyée » |
| `$warning-line` | `#C98A1E` | Contour du badge « envoyée » |

### 1.3 Règles

- **Le rouge ne sert qu’à la marque et aux retards.** Jamais pour une action, un lien ou
  une décoration.
- **Les actions sont à l’encre.** Un seul bouton plein par écran.
- **L’abricot ne porte jamais de texte blanc.** Texte encre ou brun `$warning`.
- **Les couleurs à distinguer diffèrent aussi en clarté** (rouge foncé / abricot clair dans
  la barre « à encaisser ») et sont toujours doublées d’un mot ou d’une forme.
- Pas de dégradés, pas d’ombres portées sur les panneaux.

### 1.4 Variables CSS exposées aux scripts

`--ink`, `--text`, `--muted`, `--line`, `--accent`, `--accent-soft`, `--danger`,
`--success`, `--swiss-red`, `--apricot`, `--chart-line`, `--chart-fill`,
`--chart-compare`, `--font-family` (définies dans `_tokens.scss`, lues par
`static/js/dashboard.js`).

---

## 2. Typographie

| Famille | Token | Usage | Graisses |
| --- | --- | --- | --- |
| **Inter** | `$font-family` | Toute l’interface | 400, 500, 600, 700 |
| **Inter Tight** | `$font-family-display` | Titres (`h1`–`h6`), gros montants (`.metric`), logotype | 500, 600, 700 |
| **JetBrains Mono** | `$font-family-mono` | IBAN, références QR, IDE `CHE-…`, codes de facture (`.mono`) | 400, 500 |

Chargées depuis Google Fonts dans `templates/base-base.html`.

### 2.1 Échelle

| Taille | Usage |
| --- | --- |
| 12 px | Mentions, aides sous les champs |
| 14 px | Tableaux, libellés, navigation |
| **16 px** | Texte courant (base) |
| 20 px | Titres de panneaux |
| 28 px | Titre de page (mobile) |
| 40 px | Montant principal (`.metric`) |
| 56 px | Montant héros (tableau de bord, ordinateur) |

### 2.2 Règles

- **Pas de capitales** pour les libellés, boutons ou titres. Casse de phrase partout.
- **Chiffres tabulaires** (`font-variant-numeric: tabular-nums`) pour tous les montants
  (`.amount`, `.client-amount`, `.invoice-amount`, `.metric`, `.followup-amount`).
- **Montants** : `CHF 12’400.00` — apostrophe typographique `’` comme séparateur de
  milliers, point décimal, deux décimales. La devise est petite et discrète
  (`.metric-currency`). Formaté côté serveur par le filtre `swiss_amount`, côté client par
  `Intl.NumberFormat("de-CH")`.
- **Dates** en toutes lettres : `21 novembre 2026` (filtre `swiss_date`).
- **IBAN** groupés par 4 : `CH44 3199 9123 0008 8901 2` (filtre `iban`).
- Interlignage 1,5 pour le texte, 1,1 pour les gros montants.
- Titres : Inter Tight 700, interlettrage −0,01 em ; montants héros −0,02 em.

---

## 3. Espacements, rayons, élévation

### 3.1 Échelle d’espacement (base 4)

| Token | Valeur | Usage type |
| --- | --- | --- |
| `$space-1` | 4 px | Espace icône–texte serré |
| `$space-2` | 8 px | Entre badges, entre boutons d’un groupe |
| `$space-3` | 12 px | Padding vertical des lignes de tableau |
| `$space-4` | 16 px | Padding des champs, gouttière mobile |
| `$space-5` | 24 px | Padding des panneaux, gouttière ordinateur |
| `$space-6` | 32 px | Entre sections |
| `$space-7` | 48 px | Marges de page (ordinateur) |
| `$space-8` | 64 px | Grandes respirations |

### 3.2 Rayons

| Token | Valeur | Usage |
| --- | --- | --- |
| `$radius-xs` | 3 px | Badges, champs de saisie |
| `$radius-sm` | 6 px | Boutons, menus, éléments de navigation |
| `$radius` | 10 px | Panneaux |

### 3.3 Élévation

- Panneaux : **aucune ombre** (`$shadow: none`), une bordure `$line` suffit.
- Ce qui flotte (menu « ⋯ », menu déroulant, tiroir mobile) : `$shadow-pop`.

### 3.4 Tailles de contrôle

`$control-height` = **44 px** pour les boutons, champs et entrées de navigation (cible
tactile). `.btn-sm` descend à 36 px dans les tableaux denses uniquement.

---

## 4. Composants

### 4.1 Panneau (`.panel`)
Fond papier, bordure `$line`, rayon 10 px, pas d’ombre. En-tête `.panel-header` (titre
20 px Inter Tight + action discrète `.btn-quiet` à droite), corps `.panel-body`, pied
optionnel `.panel-footer` (lien pleine largeur « Toutes les factures → »).

**À éviter** : des grilles de cartes toutes identiques. Varier les largeurs (`span-4` à
`span-8`) selon l’importance du contenu.

### 4.2 Tableau (`.panel-table`, listes DataTables)
- En-têtes en `$muted`, graisse 500, casse de phrase, filet `$line` dessous.
- Lignes séparées par `$line-soft` ; survol `$line-soft`.
- Montants alignés à droite, chiffres tabulaires, graisse 600.
- Codes de facture en mono.
- Sur mobile, les tableaux larges défilent dans leur conteneur ou passent en liste empilée
  (liste des clients et des factures).

### 4.3 Badge de statut (`.status`, `.invoice-status`)
Défini une seule fois dans `_status.scss` (mixins `status-badge`, `status-draft`,
`status-sent`, `status-overdue`, `status-paid`, `status-canceled`) et utilisé :

- par les gabarits : `<span class="status status--overdue">{% trans "Overdue" %}</span>` ;
- par la liste des factures (`invoice-list.js` → `.invoice-status--<état>`).

| Modificateur | Rendu |
| --- | --- |
| `--draft` | Contour pointillé `$faint`, texte `#3F4756`, icône crayon |
| `--sent` | Fond `$warning-soft`, contour `$warning-line`, texte `$warning`, icône avion |
| `--overdue` | Aplat `$swiss-red`, texte blanc, icône exclamation |
| `--paid` | Fond `$success-soft`, texte `$success`, icône coche |
| `--canceled` | Fond `#EBEAE4`, texte `#5A616C` barré, icône cercle barré |

Hauteur min. 26 px, rayon 3 px, 13 px de texte. Le badge s’élargit avec le libellé (allemand
« Überfällig · 12 T. ») et ne tronque jamais. Les icônes sont des masques SVG peints en
`currentColor` : elles suivent la couleur du texte et ne demandent aucune police d’icônes.

### 4.4 Boutons

| Variante | Classe | Usage |
| --- | --- | --- |
| Primaire | `.btn-primary` | Encre pleine, texte blanc. **Une seule par écran** (« Nouvelle facture », « Envoyer le rappel »). |
| Secondaire | `.btn-outline-primary`, `.btn-light` | Contour encre 1,5 px sur papier. |
| Discret | `.btn-quiet` | Texte seul, souligné au survol (« Modifier », « Toutes les factures »). |
| Destructif | `.btn-danger`, `.btn-outline-danger` | Contour rouge, texte `$danger`, rempli seulement au survol. |
| Succès | `.btn-success` | Vert sapin — réservé à « Paiement reçu » si un bouton plein est nécessaire. |
| Désactivé | `:disabled` | Contour pointillé, fond `$line-soft` : se lit désactivé sans dépendre de l’opacité. |

Hauteur 44 px, rayon 6 px, graisse 600. Icône à gauche, espacée de 8 px.

### 4.5 Menu « ⋯ » (`.row-menu`, `.invoice-row-menu`)
- Déclencheur carré 44 px (36 px dans un tableau) avec `aria-label` explicite :
  « Plus d’actions pour F-2026-041 ».
- Construit sur `<details>/<summary>` : accessible au clavier sans JavaScript.
- Ordre : actions courantes, séparateur, puis actions irréversibles (« Marquer comme
  payée… », « Annuler la facture… » en rouge). Les points de suspension signalent une
  confirmation.

### 4.6 État vide
Une phrase sympathique + une action. Exemples :

- tableau de bord sans facture ouverte : « Tout est encaissé. » ;
- liste vide : « Aucune facture à suivre. » + lien « Ajouter une facture ».

Pas d’illustration ; au besoin, la ligne de découpe `.perforation` au-dessus.

### 4.7 Erreur de chargement
- Message en `$danger` (`[data-load-error]`), qui rassure et dit quoi faire :
  « Les montants n’ont pas pu être chargés. Rechargez la page pour réessayer. »
- Pour un panneau entier : bordure `$swiss-red` 1,5 px, icône triangle, bouton
  « Réessayer » (`role="alert"`).

### 4.8 Champs
- Hauteur 44 px, bordure 1,5 px `$line-strong`, rayon 3 px, focus = anneau de focus.
- Valide : bordure `$fir` + message vert avec coche (« QR-IBAN valide · Banque Cantonale
  Vaudoise »).
- Invalide : bordure `$swiss-red` + message `$danger`.
- IBAN, référence, IDE : saisis et affichés en mono.
- Recherche Zefix : liste de résultats avec raison sociale (600), adresse (`$muted`) et
  numéro IDE en mono à droite.

### 4.9 Navigation
- **Ordinateur** (≥ 992 px) : barre latérale de 248 px sur béton, bordure droite `$line`.
  Logo en tête, bouton « Nouvelle facture », liens (Tableau de bord, Factures, Clients),
  entreprises, puis menu utilisateur et langues en pied.
- Entrée active : fond papier, texte encre 600, **petit carré rouge** à droite.
- **Mobile** : barre supérieure (menu, logo, « + »), la navigation s’ouvre en tiroir
  (`app-nav-open`), fond assombri, fermeture par la croix ou le fond.

### 4.10 Montants et barre « à encaisser »
- `.metric` : Inter Tight 700, 40 px, devise réduite en `$muted`.
- `.collect-bar` : barre de 14 px, rayon 3 px, segments séparés de 2 px — **en retard**
  rouge suisse, **en attente** abricot. Légende `.collect-legend` avec carrés de couleur
  et montants : la barre est `aria-hidden`, l’information est dans le texte.

### 4.11 Graphique du chiffre d’affaires (Chart.js 2.9)
- Ligne encre 2,5 px, aire abricot à 28 % **unie** (pas de dégradé).
- Mois à venir en pointillé gris `--chart-compare`.
- Police Inter, couleur `$muted` ; grille `$line`.
- Animation coupée si `prefers-reduced-motion: reduce`.

### 4.12 La ligne de découpe (`.perforation`)
Ciseaux + pointillé 2 px `#C9C6BC`. Décorative (`aria-hidden="true"`), une par écran au
plus, pour séparer « à faire » et « fait » (ex. le total à encaisser et la liste des
factures à suivre).

---

## 5. Écriture

- **Vouvoiement**, phrases courtes, verbes d’action sur les boutons (« Envoyer le rappel »,
  pas « Rappel »).
- **Casse de phrase** partout ; pas de point final dans les boutons et les titres.
- **Points de suspension** sur une action qui ouvre une confirmation (« Annuler la facture… »).
- Les délais se disent en jours : « En retard · 12 j », « Envoyée · J-12 »
  (allemand : « Überfällig · 12 T. », « noch 12 T. »).
- Le nom du produit s’écrit **mes factures** dans le logo, **Mes factures** en début de
  phrase dans le texte. Il ne se traduit pas (voir [logo.md](logo.md)).
- Ton : sympathique, jamais familier, jamais culpabilisant envers le client débiteur
  (« Relancer », pas « Harceler » ; « En retard », pas « Impayé ! »).
- Tous les textes passent par `{% trans %}` / `gettext` (fr, de, en).

---

## 6. Accessibilité

- **Contrastes AA** : tout texte ≥ 4,5:1 (y compris les petits libellés gris : `$muted`
  fait 7,7:1). `$faint` et l’abricot ne portent jamais de texte.
- **Focus clavier visible** partout : `box-shadow: $focus-ring` (contour encre 2 px + halo
  abricot), via `:focus-visible`.
- **Mouvement réduit** respecté : toutes les transitions et animations sont coupées sous
  `prefers-reduced-motion: reduce`, y compris celles de Chart.js.
- **Statuts** : forme + icône + mot, jamais la couleur seule.
- Éléments natifs : `<button>`, `<a href>`, `<details>`, `<label>` ; `aria-label` sur
  les boutons icône ; graphiques avec `role="img"` et `aria-label`.
- Lien d’évitement « Aller au contenu » en tête de page (`base.html`).
- Cibles tactiles ≥ 44 px.

---

## 7. Langues

- Interface en **français, allemand, anglais**. Prévoir des libellés allemands **~30 % plus
  longs** : les boutons et badges s’élargissent, les barres d’outils passent à la ligne,
  rien n’est tronqué avec `…` sauf les noms propres longs dans la navigation.
- Pas de largeur fixe sur un élément qui contient du texte traduit.
- Exemples de test : « Zahlungserinnerung senden », « Versendet · noch 12 T. »,
  « Rechnungen für Selbständige ».

---

## 8. Mobile

- Tout fonctionne sur téléphone, **en particulier le suivi des paiements** : relancer et
  marquer payée doivent être accessibles en deux gestes depuis le tableau de bord.
- Grilles en une colonne sous 768 px ; panneaux pleine largeur avec gouttière 16 px.
- Les actions principales restent atteignables au pouce (bouton « + » de la barre
  supérieure ; dans les maquettes, barre d’action collée en bas).
- Les colonnes secondaires (échéance détaillée) se masquent (`.followup-hide-sm`) mais
  l’information critique (« En retard ») reste visible sous forme de badge.

---

## 9. À faire / à ne pas faire

| ✓ À faire | ✗ À ne pas faire |
| --- | --- |
| Mettre le montant dû en premier | Commencer par un graphique |
| Un bouton plein par écran, à l’encre | Des boutons bleus, ou rouges pour une action |
| Badge forme + icône + mot | Une pastille de couleur seule |
| Mono pour IBAN / références | IBAN en texte proportionnel non groupé |
| Panneaux de largeurs variées | Une grille de cartes identiques |
| Microcopie sympathique | Illustrations, émojis, mascottes |
| Aplats et filets | Dégradés, ombres portées |
| Casse de phrase | Libellés en capitales |
