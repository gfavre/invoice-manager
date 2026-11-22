# Direction « Coupon »

> Sérieux comme une QR-facture, sympa comme un paiement reçu.

## 1. Pour qui, pour quoi

**mes factures** sert des indépendants (développeurs, graphistes, consultants) et de
petites structures suisses. Ils y passent quelques minutes par semaine, rarement par
plaisir : la facturation est une corvée. Ils veulent deux choses, dans cet ordre :

1. savoir **tout de suite qui leur doit de l’argent** ;
2. **facturer vite**, sans erreur, avec une QR-facture conforme.

Le produit est profondément suisse : QR-factures, QR-IBAN vérifiés, données d’entreprise
reprises de Zefix, montants au format `CHF 12’400.00`, dates en toutes lettres, interface
en français, en allemand et en anglais.

La direction doit donc :

- inspirer **confiance** (on parle d’argent et de documents légaux) ;
- **transpirer la suissitude** sans folklore ;
- rendre la corvée **un peu attrayante** — pas ludique, mais agréable et rapide.

## 2. L’idée : le coupon

Le bulletin de versement, puis la QR-facture, font partie du quotidien de chaque
entreprise suisse. On y trouve une rigueur de chiffres, une **ligne de découpe** avec ses
ciseaux, et un petit **carré de repérage** au cœur du code QR. C’est le vocabulaire de la
direction : il est utile (il parle de paiement), il est suisse sans être un cliché, et il
appartient à ce produit plus qu’à n’importe quel autre SaaS.

Le « coupon », c’est aussi le moment où l’on est payé : la partie qu’on détache. C’est le
seul moment vraiment agréable de la facturation, et l’interface le met en avant.

## 3. Six principes

### 3.1 L’argent dû d’abord
Chaque écran commence par « qui vous doit quoi », en grand, avant tout le reste. Sur le
tableau de bord, le montant à encaisser par entreprise ; sur la page entreprise, le bloc
« Factures ouvertes » passe avant la courbe du chiffre d’affaires ; sur le détail d’une
facture, le reste à encaisser et l’échéance.

### 3.2 La ligne de découpe
Le pointillé ✂ de la QR-facture sépare ce qui reste à faire de ce qui est fait. Il est
utilisé avec parcimonie — un par écran au maximum — comme séparateur décoratif
(`.perforation`, masqué aux lecteurs d’écran).

### 3.3 Les chiffres sont des instruments
Chiffres tabulaires partout où il y a des montants, alignés à droite. IBAN, références
QR, numéros IDE (`CHE-…`) et codes de facture en police à chasse fixe (JetBrains Mono),
groupés par 4 comme sur le bulletin. On lit et on recopie ces chiffres : ils doivent être
impossibles à confondre (0/O, 1/l).

### 3.4 Un statut, c’est une forme, un mot et une couleur
Une facture envoyée est un document légal : son statut doit se lire sans ambiguïté, même
en niveaux de gris ou pour une personne daltonienne.

| Statut | Forme | Icône | Couleur |
| --- | --- | --- | --- |
| Brouillon | contour pointillé | crayon | gris |
| Envoyée | contour plein sur abricot clair | avion en papier | brun sur abricot |
| En retard | aplat rouge, texte blanc | point d’exclamation | rouge suisse |
| Payée | teinte verte | coche | vert sapin |
| Annulée | teinte grise, texte barré | cercle barré | gris |

« En retard » n’est pas un statut en base (`Invoice.STATUS`) : c’est un état calculé
(`is_overdue`). L’interface l’affiche comme un badge à part entière parce que c’est
l’information qui compte le plus pour l’utilisateur.

### 3.5 Le rouge ne sert qu’à deux choses
La **marque** (le petit carré rouge) et les **retards**. Jamais pour une action, jamais pour
décorer. Les actions destructives (annuler, supprimer) sont *contournées* de rouge, pas
remplies, pour ne pas être confondues avec un retard.

### 3.6 Le sourire est dans les mots
Pas d’illustrations, pas de dégradés, pas d’émojis, pas de mascotte. La sympathie passe
par la microcopie : « Bonjour Nora. », « Tout est encaissé. Allez faire une rando. »,
« Vos données sont intactes. » Courte et directe. On vouvoie l’utilisateur, comme dans
tout cadre professionnel en Suisse.

## 4. Les choix, et pourquoi

### 4.1 Les actions passent du bleu à l’encre
L’ancien accent `#2d5be3` faisait « SaaS générique ». Les boutons principaux sont
désormais à l’encre `#142033` : plus sobre, plus suisse, et cela laisse le rouge, le vert
et l’abricot porter seuls le sens (retard, payé, en attente). Les liens sont à l’encre,
soulignés au survol.

### 4.2 Le fond passe de gris froid à « béton »
`#f4f5f7` (gris bleuté d’outil) devient `#f1f0eb`, un gris minéral légèrement chaud. Les
panneaux blancs se détachent par la valeur seule, **sans ombre portée**. On évite le
crème, trop « papeterie ».

### 4.3 Un vert sapin et un abricot
Le vert `#1f6b4e` (sapin) remplace un vert plus vif : il passe AA sur blanc et évoque le
« payé » sans crier. L’abricot `#f2b04a` est la touche sympa : il marque ce qui est en
attente, le halo du focus clavier et l’aire de la courbe du chiffre d’affaires. Il est
toujours accompagné de texte encre ou brun (jamais de texte blanc sur abricot).

### 4.4 Hanken Grotesk devient Inter
Inter offre de vrais chiffres tabulaires, une apostrophe suisse (`’`) propre, une
couverture linguistique complète et une chasse compacte qui encaisse les libellés
allemands 30 % plus longs. **Inter Tight** sert aux titres et aux gros montants,
**JetBrains Mono** aux IBAN, références et codes.

### 4.5 Ce qui ne change pas
L’encre (à peine assombrie), le rouge suisse `#e2001a`, la structure de navigation
(barre latérale sur ordinateur, tiroir sur mobile), la pile technique (Django, Bootstrap 4.6
/ SB Admin 2, jQuery, Chart.js 2.9, SCSS via gulp) — et **l’apparence des factures**.

### 4.6 Pas de croix suisse
La croix suisse et les armoiries sont protégées par la loi sur la protection des armoiries
(LPAP, en vigueur depuis 2017) ; leur usage commercial est très encadré. Le carré de
repérage du code QR donne le même clin d’œil sans risque juridique.

## 5. Ce qu’on s’interdit

- les libellés en capitales ;
- les dégradés décoratifs (y compris sous la courbe du graphique) ;
- les cartes identiques répétées partout ;
- les ombres portées sur les panneaux ;
- le rouge pour une action ;
- un statut signalé par la couleur seule ;
- les illustrations et les émojis ;
- toute modification du rendu des factures envoyées aux clients.
