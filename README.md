# Simulations — Maths & Sciences

**Site en ligne : [lyceedesmetiers-maths-sciences.github.io/Simulations](https://lyceedesmetiers-maths-sciences.github.io/Simulations/)**

Portail des simulations interactives de mathématiques et de sciences pour le CAP et le Bac Pro (CAP 1re et 2e année, 2nde Bac Pro, Terminale Bac Pro). Une page unique pour chercher, filtrer et lancer les simulations directement dans le navigateur : en classe, sur l'ordinateur de la salle, sur tablette ou à la maison.

Ce dépôt remplace la première tentative, [LyceeDesMetiers-Maths-Sciences/SimMathsSciences](https://github.com/LyceeDesMetiers-Maths-Sciences/SimMathsSciences), qui n'offrait pas de site et ne permettait pas d'utiliser les simulations en ligne (Pages désactivé, aucun index, fichiers à télécharger un par un). L'ancien dépôt est conservé tel quel.

## Le site en un coup d'œil

- **17 simulations** publiées, réparties en 4 niveaux (CAP 1re, CAP 2e, 2nde Bac Pro, Terminale Bac Pro) et 2 matières (Maths, Sciences).
- **Recherche** insensible aux accents et aux majuscules, filtres par niveau, matière, type (simulation / évaluation) et **sélection de l'enseignant** (★, 9 simulations).
- **Ouverture en un clic** dans un nouvel onglet, ou **téléchargement** du fichier HTML pour travailler hors connexion.
- **Aucune installation, aucun compte, aucune dépendance** : le portail et les simulations sont des fichiers statiques.
- **Accessible et responsive** : utilisable au clavier, sur téléphone, tablette et ordinateur ; le catalogue reste consultable sans JavaScript.

## Contenu du dépôt

    index.html                 portail du catalogue (généré par outils/build_site.py)
    simulations/*.html         les 17 simulations publiées, copiées à l'identique
    data/simulations.json      manifeste du site : métadonnées, tailles, empreintes SHA-256, dates
    assets/portail.css         styles du portail
    assets/portail.js          recherche, filtres, état d'URL
    assets/favicon.svg         icône du site
    assets/vignettes/*.webp    captures 16:10 des simulations (facultatives ; visuel de repli sinon)
    outils/build_site.py       générateur du site (Python 3, bibliothèque standard uniquement)
    outils/catalogue.json      métadonnées éditoriales : titres, thèmes, descriptions, tags, marques
    README.md, LICENSE         ce fichier et la licence

Le dossier **tests/** (recette locale Playwright, captures, rapports) n'est pas versionné.

## Utiliser le site

1. Ouvrir [le portail](https://lyceedesmetiers-maths-sciences.github.io/Simulations/).
2. Choisir un niveau ou taper un mot-clé (par exemple « fractions », « proba », « pH »). Les filtres se combinent ; l'adresse de la page reflète la sélection, elle peut donc être partagée telle quelle.
3. Cliquer sur **Ouvrir la simulation** : elle s'ouvre dans un nouvel onglet et fonctionne immédiatement. Le bouton **Télécharger** enregistre le fichier HTML, à ouvrir ensuite sans connexion.

Les simulations sont des fichiers HTML autonomes (CSS et JavaScript inclus). Trois d'entre elles — « D'une situation à une courbe », « Simulations de chute » et « ÉquaQuest — Jeu & Balance » (2nde Bac Pro) — chargent en plus des polices Google Fonts, de façon facultative : si le réseau les bloque, elles s'affichent avec les polices système.

## Mettre à jour le site

La **source de vérité** est le dossier :

    /home/jeanpat/Documents/LycéePro/2026-2027/Simulations/PUBLICATION_GITHUB

Seuls les fichiers **.html placés à la racine** de ce dossier sont publiés. Les sous-dossiers bad/ (écartées) et Retravailler/ (à refaire) ne sont pas publiés. Le README.md et le MANIFESTE.json de ce dossier décrivent l'inventaire complet des séquences (70 fichiers) et ne reflètent pas le tri : ne pas s'y fier pour savoir ce qui est publié.

Prérequis : Python 3, sans dépendance à installer.

1. Mettre à jour (ou déposer) la simulation dans la racine du dossier source, en respectant le motif Niveau_Matiere_Sequence_Livrable[_Sujet].html (Niveaux : 1CAP, 2CAP, 1BP, 2BP, TermBP ; Matières : Ma, Sc, Trans ; Livrables : Sim, Eval, Cours, TP, Ex, FC, ExQCM).
2. Pour une **nouvelle** simulation, ajouter une entrée dans outils/catalogue.json : fichier, titre, theme, description, tags et marque (voir les 17 entrées existantes). Le build refuse de publier un fichier sans entrée : c'est volontaire, pour que chaque simulation ait un titre et une description relus.
3. Reconstruire le site :

       python3 outils/build_site.py --source "/home/jeanpat/Documents/LycéePro/2026-2027/Simulations/PUBLICATION_GITHUB" --sync-marques

   Options : --source DOSSIER (autre dossier de même structure), --sync-marques (relit marques.txt et favoris.txt de la source), --date AAAA-MM-JJ (date de génération, par défaut aujourd'hui). Sans --source, le script utilise le dossier ci-dessus.
   Le build copie les simulations dans simulations/, retire celles qui ne sont plus dans la source, calcule tailles, dates et SHA-256, régénère data/simulations.json et index.html, puis affiche le récapitulatif.
4. Vérifier localement :

       python3 -m http.server 8000

   puis ouvrir http://localhost:8000/ (et tester les simulations).
5. Committer et pousser sur main : GitHub Pages redéploie le site automatiquement (quelques dizaines de secondes).

### Marques de l'enseignant

Les marques viennent de la source : **marques.txt** fait foi ; **favoris.txt** complète les fichiers qui n'y figurent pas. Quatre valeurs : favori, important, urgent, ou « - » (aucune).

- **favori** : sélection de l'enseignant, affichée sur le site (étoile ★ et filtre « Sélection »).
- **important** (« à vérifier ») et **urgent** (« à corriger en priorité ») : contrôle qualité interne. Ces marques sont conservées dans data/simulations.json (champ marque) mais **ne sont pas affichées** sur le site public.

L'option --sync-marques reporte les marques de la source dans outils/catalogue.json avant de construire. Sans elle, le build utilise les marques déjà présentes dans le catalogue.

### Vignettes

Les vignettes sont facultatives : si assets/vignettes/<id>.webp existe (id = nom du fichier sans .html), la carte l'affiche ; sinon un visuel de repli coloré prend le relais. Pour en ajouter ou en refaire : capturer la simulation (format 16:10, 720×450 environ), enregistrer en WebP, relancer le build.

## Ajouter une simulation : résumé

1. La placer dans la racine du dossier source avec le bon nom.
2. Ajouter son entrée dans outils/catalogue.json (titre, thème, description, tags, marque).
3. Lancer build_site.py --source … --sync-marques.
4. Relire le site en local, puis pousser sur main.

Une simulation retirée de la racine disparaît du site au build suivant ; son entrée de catalogue est ignorée avec un avertissement et peut être supprimée.

## Fonctionnement technique

- **Site 100 % statique**, sans framework ni build Node : HTML généré une fois, CSS et JavaScript locaux. Aucune requête externe, aucun traceur, aucune requête réseau au chargement (les données de filtrage sont dans le HTML). Le portail fonctionne hors ligne et même ouvert en file://.
- **Sans JavaScript**, toutes les cartes et tous les liens restent disponibles ; la barre de recherche et de filtres est simplement masquée.
- **Recherche** normalisée (minuscules, sans accents), multi-mots et par préfixe ; **filtres** combinables ; **état d'URL** partageable (?q=…&niveau=…&matiere=…&type=…&selection=1).
- **Cartes** : vignette ou repli, badges niveau/matière/type, étoile pour la sélection, titre, thème, description, tags, lien « Ouvrir la simulation » (nouvel onglet) et lien « Télécharger ».
- **Accessibilité** : structure sémantique, lien d'évitement, focus visible, contrastes AA, aria-pressed et aria-live pour les filtres et le compteur, respect de prefers-reduced-motion, feuille de style d'impression.
- **data/simulations.json** : version, date de génération, site, niveaux, matières, livrables, total (nombre, octets), et pour chaque simulation : id, fichier, href, titre, theme, description, tags, niveau, niveau_libelle, matiere, matiere_libelle, livrable, livrable_libelle, marque, favori, octets, sha256, mtime, vignette (null si absente).
- **GitHub Pages** : Settings → Pages → Deploy from a branch → main / (root). Le fichier .nojekyll évite le traitement Jekyll. Aucun workflow n'est nécessaire.

## Licence et crédits

Les simulations et les textes de ce dépôt sont diffusés sous licence **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.fr)** : utilisation, modification et partage libres à des fins non commerciales (enseignement, formation), avec attribution.

Attribution : **SMS — SimMathsSciences** · Lycée des Métiers — Maths & Sciences, 2026-2027.

Ce dépôt est le successeur de [SimMathsSciences](https://github.com/LyceeDesMetiers-Maths-Sciences/SimMathsSciences). Pour signaler une erreur ou proposer une amélioration : ouvrir une *issue* dans l'onglet Issues.
