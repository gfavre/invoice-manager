# Design de mes factures

Documentation de la refonte visuelle du back-office (anciennement « Beyond the Admin »),
direction **« Coupon »** : *sérieux comme une QR-facture, sympa comme un paiement reçu.*

| Document | Contenu |
| --- | --- |
| [brief.md](brief.md) | Le brief d’origine : produit, pages, livrables, contraintes. |
| [direction.md](direction.md) | La direction visuelle : intention, principes, choix et justifications. |
| [style-guide.md](style-guide.md) | Le guide de style : couleurs, typographie, espacements, composants, statuts, écriture, accessibilité, langues, mobile. |
| [logo.md](logo.md) | Le logo « mes factures » : symbole, logotype, pistes explorées, déclinaisons, règles d’usage, fichiers. |
| [implementation.md](implementation.md) | L’intégration dans le code : tokens, partials SCSS, gabarits, ce qui est fait et ce qui reste. |

## Maquettes

Les maquettes (tableau de bord, page entreprise, détail de facture, sur ordinateur et sur
mobile), la planche des composants, la correspondance des tokens et la planche du logo sont
sur le canvas Claude Design « Beyond the Admin — direction « Coupon » ». Les maquettes sont
une **cible** : ce qui est réellement livré dans le code est décrit dans
[implementation.md](implementation.md).

## Règle d’or

> **Le rendu des factures ne change pas.** La facture envoyée au client (gabarit
> `invoices/detail.html`, PDF rendu par Playwright, QR-facture) est un document légal et
> garde exactement son apparence. La refonte ne concerne que l’interface du back-office.
