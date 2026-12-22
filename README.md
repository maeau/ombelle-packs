# Galerie de packs Ombelle

Packs d'apps partagés par la communauté pour [Ombelle](https://github.com/maeau). L'app lit ce dépôt en lecture seule et installe un pack en un clic.

## Proposer un pack
1. Dans Ombelle, ouvre ton pack (Packs d'apps) et clique sur **Exporter…**.
2. Envoie le fichier `.json` sur le serveur Discord d'Ombelle (salon des packs), avec une phrase de description.
3. Il est relu avant d'être ajouté ici.

## Règles
- Seulement des raccourcis, textes et actions intégrées : **aucun pack qui lance un programme** n'est accepté.
- Pas d'images ni de chemins de fichiers.
- Un pack par logiciel et par usage ; nom clair, description courte.

## Ajouter un pack (mainteneurs)
1. Mettre le fichier dans `packs/<id>.json` (id en minuscules, chiffres et tirets).
2. Ajouter son auteur et sa description dans `packs/meta.json`.
3. Lancer `python tools/make-index.py` : il calcule l'empreinte SHA-256 de chaque pack (l'app refuse un pack qui ne correspond pas) et refuse les packs qui lancent des programmes.
4. Committer `index.json` avec le pack.

---

# Ombelle pack gallery
Community app packs for Ombelle. Export a pack from Ombelle and share it on the Ombelle Discord; packs are reviewed before being added. Packs that launch programs are never accepted.

## Icônes
Chaque pack peut avoir une icône dans `packs/meta.json` (`icon`) : une couleur et soit un tracé SVG 24×24 (seulement des tracés du projet [Simple Icons](https://simpleicons.org), sous licence CC0), soit 1 à 3 initiales. Les marques restent à leurs propriétaires. Dans Ombelle, si le logiciel est installé sur le PC, c'est sa vraie icône qui s'affiche.
