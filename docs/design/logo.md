# Logo — mes factures

## 1. Le nom

Le service s’appelle **mes factures** : un nom simple, possessif, qui dit exactement ce
qu’on y trouve et place l’utilisateur au centre (« *mes* factures », pas « les factures »).

- **Dans le logo** : toujours en minuscules, « mes » en Inter Tight 500, « factures » en
  Inter Tight 700, interlettrage −0,04 em, espace de 0,22 em entre les deux mots.
- **Dans le texte courant** : « Mes factures » en début de phrase, « mes factures » ailleurs ;
  sans guillemets, sans italique.
- **Le nom ne se traduit pas.** En allemand et en anglais, c’est la signature qui porte la
  langue :
  - FR : *Factures QR pour indépendants*
  - DE : *QR-Rechnungen für Selbständige*
  - EN : *QR-bills for Swiss freelancers*

### Points d’attention (non bloquants, à trancher par le porteur du projet)

- **Protection** : « mes factures » est descriptif ; l’IPI refuse souvent d’enregistrer ce
  type de nom comme marque verbale. Le **symbole** doit porter seul l’identité et peut,
  lui, faire l’objet d’un dépôt de marque figurative.
- **Clientèle alémanique** : un nom français pour un produit trilingue. La signature
  traduite compense ; à valider avec quelques utilisateurs germanophones.
- **Domaine** : vérifier la disponibilité de `mesfactures.ch` et des variantes.

## 2. Le symbole « Coupon »

Une QR-facture vue de très loin, réduite à trois éléments :

1. **le récépissé**, la bande étroite à gauche ;
2. **la ligne de découpe**, en pointillé ;
3. **la section paiement**, avec le **carré de repérage** du code QR, dont le cœur est le
   seul point rouge.

Le rouge tient dans un seul petit carré, comme dans le reste de l’interface. Il n’y a pas
de croix suisse (protégée par la LPAP) : le carré de repérage donne le clin d’œil suisse
sans risque juridique.

### Construction (grille de 64)

| Élément | Géométrie |
| --- | --- |
| Tuile | 64 × 64, rayon 12, encre `#142033` |
| Ligne de découpe | x = 21, de y = 8 à 56, trait 3, tirets 4/4, béton `#F1F0EB` |
| Carré de repérage | contour 3,5 blanc, côté extérieur 26 (x 29–55, y 19–45), rayon 3,5 |
| Cœur | 12 × 12 en (36, 26), rayon 2, rouge `#E2001A` |

### Petites tailles

En dessous de 24 px, le symbole est simplifié (`favicon.svg`, grille de 16) : la ligne
devient pleine et le carré de repérage se réduit au cœur rouge.

## 3. Pistes explorées

| Piste | Idée | Verdict |
| --- | --- | --- |
| **A · Coupon** | La QR-facture en un signe | **Retenue** : propre à ce produit, lisible jusqu’à 16 px |
| B · Repère | Tuile encre + carré rouge centré (maquettes précédentes) | Sobre mais trop générique pour être protégé |
| C · Ticket | Tuile à encoches, pointillé horizontal | Plus ludique, mais évoque la billetterie plus que la facture |

## 4. Déclinaisons et fichiers

Tous les fichiers sont dans `beyondtheadmin/static/images/brand/` et
`beyondtheadmin/static/images/favicons/`.

| Fichier | Usage |
| --- | --- |
| `brand/mark.svg` | Symbole couleur, sur fond clair |
| `brand/mark-reversed.svg` | Symbole sur fond encre (tuile béton, traits encre, cœur rouge) |
| `brand/mark-mono.svg` | Symbole une couleur (encre, éléments évidés) — tampon, fax, gravure |
| `brand/logo.svg` | Symbole + logotype, sur fond clair |
| `brand/logo-reversed.svg` | Symbole + logotype, sur fond encre |
| `brand/favicon.svg`, `favicons/favicon.svg` | Favicon vectoriel simplifié |
| `favicons/favicon.ico` | 16, 32 et 48 px |
| `favicons/favicon-16x16.png`, `favicon-32x32.png` | Favicons PNG |
| `favicons/apple-touch-icon.png` | 180 px, fond encre plein (iOS arrondit lui-même) |
| `favicons/android-chrome-192x192.png`, `-512x512.png` | Icônes d’application |
| `templates/partials/brand.html` | Le logo inline dans l’interface (barre latérale, barre mobile) |

> Les fichiers `logo*.svg` utilisent du texte SVG (`Inter Tight`, repli Arial). Pour
> l’impression ou un usage hors web, **vectoriser le texte** (contours) dans un éditeur
> avant diffusion.

## 5. Règles d’usage

- **Zone de protection** : la moitié de la hauteur du symbole tout autour.
- **Taille minimale** : symbole de 20 px à l’écran, 8 mm à l’impression ; en dessous,
  utiliser le favicon simplifié.
- **Fonds** : couleur sur papier ou béton ; version inversée sur encre ; mono sur photo
  ou support une couleur.
- **Interdits** : déformer, recolorer, ajouter une ombre, un contour ou un dégradé,
  remplacer le carré par une croix suisse, écrire le nom en capitales ou dans une autre
  police, séparer le rouge du carré de repérage.

## 6. Ce que le logo ne touche pas

Le logo de **l’entreprise de l’utilisateur** (champ `Company.logo`) reste celui qui figure
sur ses factures. Le logo *mes factures* n’apparaît jamais sur une facture envoyée.
