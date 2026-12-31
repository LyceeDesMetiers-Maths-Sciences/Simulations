# Parcours — Maths & Sciences

[Site en ligne](https://lyceedesmetiers-maths-sciences.github.io/Simulations/) · [Activités](https://lyceedesmetiers-maths-sciences.github.io/Simulations/activites.html) · [Simulations à venir](https://lyceedesmetiers-maths-sciences.github.io/Simulations/simulations-a-venir.html) · [Espace enseignant](https://lyceedesmetiers-maths-sciences.github.io/Simulations/enseignant/)

**TL;DR** — Un site statique de parcours de mathématiques et de sciences du CAP au Bac Pro : choisir sa classe et sa matière, entrer dans un chapitre, tester ses prérequis, parcourir les niveaux et ouvrir les simulations. Pas de compte, pas de serveur, pas de collecte de données en Phase 1.

## En bref

- **4 classes** : 1CAP, 2CAP, 2e Bac Pro, Terminale Bac Pro ; 1re Bac Pro en préparation.
- **29 chapitres**, **87 niveaux**, **44 activités interactives** (42 simulations + 2 évaluations).
- **2CAP Sciences** : cinq chapitres (mécanique, chimie, thermique, acoustique, optique) et dix simulations, dont le prolongement hors programme « Poussée d'Archimède » en mécanique.
- **Terminale BP Maths** : six chapitres, dont statistiques à deux variables, fonctions polynômes de degré 3 et Bac + (logarithme décimal, exponentielle de base 10).
- **Repasser en bleu** (1CAP) : activité Codablock sur grille 6×6 — suivre le trajet rouge, puis revenir en repassant en bleu par les points de contrôle.
- **Proportionnalité 1CAP** : cinq niveaux — reconnaître et calculer, pourcentages et échelles, **Graphique de proportionnalité** (n3), **Formules, triangle et dimensions** (n4 : d = v × t, ax = b, équation aux dimensions) et **Unité de passage, débit et densité** (n5, cointervention : ERP, débit, jauge).
- **Tableur — main courante** (1CAP, Statistique n4) : main courante de 120 événements, formules SOMME/COUNTIF/MOYENNE, fréquences, pourcentages et évolution.
- **Poussée d'Archimède** (2CAP, Mécanique n2, prolongement hors programme) : poids dans l'air, poids apparent, poussée, volume immergé et flottaison.
- **3 diagnostics de prérequis** : algèbre (D1), automatismes (D2), grandeurs et unités (D3), avec profil par compétence et export.
- **9 ressources générales** hors parcours : jeux, révisions, outils.
- **29 emplacements « Simulations à venir »** pour les contenus en préparation.
- **Espace enseignant** : application locale « Analyse des évaluations », sans login.

## Utiliser le site

- **Élève** : choisir sa classe et sa matière, ouvrir un chapitre, faire le diagnostic conseillé, puis travailler les niveaux dans l'ordre. Les simulations s'ouvrent dans un nouvel onglet et fonctionnent hors ligne.
- **Enseignant** : faire exporter les copies par les élèves (JSON et clé `.txt`), puis les importer dans [Analyse des évaluations](https://lyceedesmetiers-maths-sciences.github.io/Simulations/enseignant/analyse-evaluations.html). Les données restent dans le navigateur du poste.

## Mettre à jour le site

Le site est généré localement (Python 3, sans dépendance) et publié sur GitHub Pages.

```bash
python3 outils/build_site.py --source "<chemin>/PUBLICATION_GITHUB" --lycee-root "<chemin>/2026-2027"
python3 -m http.server 8000   # prévisualisation
```

Puis committer et pousser sur `main` : GitHub Pages redéploie le site. Procédure complète, sources, noms publics, diagnostics et feuille de route : [docs/README-detaille.md](docs/README-detaille.md).

## Technique et données

Site statique (HTML/CSS/JS) hébergé sur GitHub Pages ; aucun cookie de suivi, aucun traceur, aucune base de données en Phase 1. Les résultats d'évaluation restent dans le navigateur ou dans des fichiers locaux. Accessibilité : navigation clavier, focus visibles, contrastes AA, `aria-live`, `prefers-reduced-motion`.

## Licence et crédits

Contenus sous **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.fr)** (usage non commercial, avec attribution). Attribution : **SMS — SimMathsSciences**, Lycée des Métiers — Maths & Sciences. Polices locales **Fira Sans**, **Fira Sans Condensed** et **JetBrains Mono** sous licence SIL OFL 1.1 (voir [assets/fonts/](assets/fonts/)). Crédits complets : [docs/README-detaille.md](docs/README-detaille.md#licence-et-crédits).
