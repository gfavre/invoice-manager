# Brief pour Claude Design : réimaginer Beyond the Admin

## Accès

- L'application tourne en local sur **http://localhost:8000**.
- Connexion sur **http://localhost:8000/accounts/login/**, avec l'adresse email et le mot de passe que je te donne dans le chat. Ne les note nulle part.
- Une fois connecté, ne modifie aucune donnée :
  - n'envoie ni facture ni rappel ;
  - ne marque rien comme payé ;
  - ne supprime rien.

  Si tu veux voir un formulaire, ouvre-le, mais ne l'enregistre pas.

## Le produit

Beyond the Admin est un back-office de facturation pour indépendants et petites entreprises suisses. On y gère ses clients, on rédige des factures, on les envoie en PDF avec une QR-facture suisse, on suit les paiements et les rappels, et on voit son chiffre d'affaires de l'année. Un utilisateur peut gérer plusieurs entreprises.

Les utilisateurs sont des freelances (développeurs, graphistes, consultants) et de petites structures. Ils y passent quelques minutes par semaine. Ils veulent savoir tout de suite qui leur doit de l'argent, et facturer vite.

L'interface existe en français, en allemand et en anglais. Les montants sont au format suisse (CHF 12’400.00) et les dates en toutes lettres (21 novembre 2026).

## Ce que j'attends

Réimagine le design de l'application dans l'esprit « **sérieux, suisse, mais un peu sympa** ». Je veux une vraie proposition de direction visuelle, pas une retouche. Elle peut remettre en cause la mise en page, la navigation et la hiérarchie, du moment qu'elle reste réalisable par-dessus la stack actuelle.

Pages à parcourir, par ordre d'importance :

1. **Tableau de bord** (`/`) : par entreprise, le montant à encaisser (en attente / en retard) et les factures à suivre.
2. **Page entreprise** (depuis le tableau de bord, clic sur le nom) : courbe du chiffre d'affaires mensuel, factures ouvertes, coordonnées, textes d'email, liste des factures.
3. **Liste des clients** (`/clients/`) : recherche, tri, montant à encaisser par client.
4. **Liste des factures** (`/invoices/`) : filtres par statut, client et année.
5. **Détail d'une facture**, **envoi par email** et **éditeur de facture** (une app Vue). Ces pages n'ont pas encore été retravaillées : c'est là qu'il y a le plus à gagner.
6. **Navigation** : barre latérale sur ordinateur, tiroir sur mobile.

Livrables :

- **La direction** : palette (4 à 6 couleurs en hex), typographie, échelle d'espacements et de rayons, et les principes qui la rendent propre à ce produit.
- **Des maquettes** du tableau de bord, de la page entreprise et du détail d'une facture, sur ordinateur et sur mobile.
- **Les composants récurrents** : panneau, tableau, badge de statut (brouillon, envoyée, en retard, payée, annulée), boutons, menu « ⋯ », état vide, erreur de chargement.
- **La correspondance avec les tokens existants** (`beyondtheadmin/static/sass/_tokens.scss`), pour que l'intégration ne soit qu'une affaire de variables et de quelques gabarits.

## Contraintes

- **Stack** : templates Django sur Bootstrap 4.6 / SB Admin 2, jQuery, Chart.js 2.9, SCSS compilé par gulp. Pas de nouveau framework.
- **Situation actuelle** :
  - police Hanken Grotesk ;
  - encre `#15233b`, fond `#f4f5f7`, accent bleu `#2d5be3` pour les actions ;
  - rouge suisse `#e2001a` réservé à la marque et aux retards.

  Tu peux tout changer, mais justifie-le.
- **Statuts** : une facture envoyée est un document légal. Les statuts doivent être immédiatement lisibles, et pas uniquement par la couleur.
- **Accessibilité** : contrastes AA, focus clavier visible, mouvement réduit respecté.
- **Mobile** : tout doit fonctionner sur téléphone, en particulier le suivi des paiements.
- **Textes** : tous les textes sont traduits. Prévois des libellés allemands plus longs d'environ 30 %.
- **À éviter** : pas de capitales pour les libellés, pas de dégradés décoratifs, pas de cartes identiques partout.
