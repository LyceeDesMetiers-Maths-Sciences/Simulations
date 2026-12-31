# Parcours — Maths & Sciences — documentation détaillée

> **Documentation détaillée.** Le point d'entrée du dépôt est le [README principal](../README.md).
> Ce document conserve la structure complète, les procédures de mise à jour, le format des diagnostics et la feuille de route.

**Site en ligne : [lyceedesmetiers-maths-sciences.github.io/Simulations](https://lyceedesmetiers-maths-sciences.github.io/Simulations/)**

Un site pour organiser les simulations et les parcours de mathématiques et de sciences du CAP au Bac Pro : choisir sa classe et sa matière, entrer dans un chapitre, **tester ses prérequis**, suivre les **niveaux**, ouvrir les simulations, explorer des ressources générales et télécharger ses bilans.

Ce dépôt est la **Phase 1** du projet (site statique, sans compte ni serveur). Les phases suivantes — suivi personnalisé avec login, monitoring IA, produit commercial — sont cadrées dans la feuille de route ci-dessous et ne sont pas encore implémentées.

Ce dépôt remplace la première tentative, [SimMathsSciences](https://github.com/LyceeDesMetiers-Maths-Sciences/SimMathsSciences), qui ne proposait pas de site et ne permettait pas d'utiliser les simulations en ligne. L'ancien dépôt est conservé tel quel.

## Ce que propose le site

- **Par classe et par matière** : CAP 1re année, CAP 2e année, 2nde Bac Pro, Terminale Bac Pro ; Maths et Sciences.
- **29 chapitres** et **87 niveaux** progressifs (par exemple : ÉquaQuest Niveaux 1 à 4 ; Statistique 1CAP en quatre niveaux (dont tableur — main courante) ; Proportionnalité 1CAP en cinq niveaux (dont représentation graphique, formules/triangle/dimensions et cointervention) ; Coordonnées et algorithmique 1CAP en deux niveaux ; Fonctions 2CAP en deux niveaux ; Probabilités 2CAP en quatre niveaux ; **sciences 2CAP en cinq chapitres** — mécanique (avec prolongement hors programme poussée d'Archimède), chimie, thermique, acoustique, optique ; **Terminale BP Maths en six chapitres** — dérivation, suites, probabilités, statistiques à deux variables, polynômes de degré 3, Bac + logarithme décimal et exponentielle de base 10 ; Probabilités conditionnelles Niveaux 1 à 5 ; Suites Niveaux 1 à 5 ; Fonctions 2nde BP en deux niveaux ; Statistique 2nde BP en trois niveaux).
- **Prérequis** : chaque chapitre indique les diagnostics à passer avant de commencer.
- **3 diagnostics de prérequis** interactifs, avec profil par compétence et niveau de maîtrise :
  - D1 « Passage à l'algèbre » : priorités de calcul, relatifs, fractions, substitution, égalités et équations, mise en équation ;
  - D2 « Automatismes — ×10, ×100, ×1000 et ÷10, ÷100, ÷1000 » : décalage de virgule, ordres de grandeur, puissances de 10, applications aux unités et à la chimie ;
  - D3 « Grandeurs, unités et conversions » : distinguer grandeur, unité et valeur ; symboles et unités usuelles ; préfixes ; conversions simples et composées ; cohérence et ordre de grandeur.
- **44 activités interactives** (42 simulations et 2 évaluations) de la sélection, dont Fonctions Partie 1 dans sa version la plus récente (v11GLM53). Chaque simulation s'ouvre dans un nouvel onglet et fonctionne en ligne ; elle peut aussi être téléchargée pour travailler hors connexion.
- **9 ressources générales** (hors parcours) : 6 activités — NOVA, TRIAGE, Menteurs & probabilités, Douane bayésienne, Jeu de la vie, Probabilités conditionnelles — révisions — et 3 outils — boulier soroban, règle à calcul (manuel interactif et missions). Page dédiée, sans classe ni chapitre ; 4 d'entre elles chargent des polices Google Fonts de façon facultative (sans réseau, polices système).
- **29 simulations à venir** (hors parcours) : une page « Simulations à venir » présente les emplacements réservés aux simulations non encore publiées, par classe et par matière — objectifs, capacités et connaissances, sans lien de simulation. Ces emplacements ne sont pas jouables et aucune date de publication n'est annoncée ; voir la section dédiée ci-dessous.
- **Espace enseignant sans login** : l'application locale [Analyse des évaluations](../enseignant/analyse-evaluations.html) est déployée sur le site ; les diagnostics exportent le format de copie qu'elle sait analyser (profil, positionnement, évolution, assistant LLM optionnel).

### Limites assumées de la Phase 1

- **Pas de compte ni de suivi persistants** : la progression affichée est une progression pédagogique (ordre conseillé, niveaux, prérequis), pas un tableau de bord élève. Les résultats d'un diagnostic restent dans le navigateur et dans le fichier téléchargé.
- **Pas d'IA en production**, pas de collecte de données d'élèves, pas de base de données.
- **Diagnostics en version « pilote »** : les banques d'items sont originales, fondées sur les programmes et les documents de remédiation de l'enseignant ; elles doivent être validées par l'enseignant avant un usage officiel.
- Les simulations ne sont pas modifiées : leurs niveaux internes sont affichés et consignés dans les parcours, mais l'élève choisit le niveau dans la simulation.
- **Limite cosmétique connue** : les simulations et l'application Analyse des évaluations ne déclarent pas d'icône ; le navigateur demande alors <code>/favicon.ico</code> à la racine du domaine, hors de ce dépôt (404 sans conséquence dans la console). Le portail, lui, déclare ses icônes et n'a pas ce 404.
- **Simulations à venir** : les 29 emplacements réservés (dont la 1re Bac Pro en préparation) décrivent des simulations non encore publiées. La page ne contient aucun lien de simulation ni de date de publication ; elle est hors parcours et n'est pas comptée dans les 38 activités ni dans les 82 niveaux. L'inventaire et ses réserves sont tenus par l'équipe contenu dans <code>outils/emplacements.json</code>.
- **Ressources générales hors parcours** : elles ne sont rattachées à aucun chapitre et ne sont pas suivies par les diagnostics. La Règle à calcul — manuel interactif est conçue pour un grand écran (défilement horizontal sur mobile) ; NOVA et TRIAGE se jouent au pointeur (astuce sur la carte).

## Utiliser le site

### Élève

1. Ouvrir le [site](https://lyceedesmetiers-maths-sciences.github.io/Simulations/), choisir sa classe et sa matière.
2. Entrer dans un chapitre : lire les prérequis, faire le diagnostic conseillé (renseigner son nom **ou** son code élève et sa classe), consulter son profil par compétence.
3. Télécharger son bilan (.json et clé .txt) et/ou l'imprimer.
4. Suivre les niveaux du chapitre : ouvrir la simulation, choisir le niveau indiqué, revenir au parcours pour le niveau suivant.
5. Explorer les **ressources générales** (jeux, révisions, outils) depuis la page dédiée : elles se jouent ou se manipulent sans compte.

Le portail et les diagnostics n'utilisent ni cookie de suivi, ni traceur, ni requête externe ; aucune donnée n'est envoyée à un serveur. Quatre ressources générales chargent des polices Google Fonts de façon facultative (elles restent utilisables sans réseau, avec les polices système). Un diagnostic fonctionne hors ligne (données et corrigé sont dans la page, version formative, pas un examen sécurisé).

### Enseignant

1. Consulter l'**espace enseignant** du site : il explique le parcours diagnostic → export → analyse.
2. Les élèves exportent leurs copies (.json, éventuellement accompagnées du fichier de clé .txt) et les transmettent (dossier partagé, ENT, etc.).
3. Importer ces fichiers dans **Analyse des évaluations** : le statut d'intégrité, le profil par compétence, le positionnement et l'évolution sont calculés ; les listes de classes s'importent depuis un export Pronote/CSV (voir l'aide intégrée de l'application). L'assistant LLM est désactivé par défaut, optionnel, et ne reçoit qu'un résumé pseudonymisé.
4. Les résultats restent dans le navigateur du poste enseignant (mémoire + localStorage) ; ne pas mettre de données d'élèves dans le dépôt.

## Structure du dépôt

    index.html                         accueil : classes, matières, chapitres, diagnostics
    activites.html                     toutes les activités du parcours (recherche, filtres, favoris)
    ressources.html                    ressources générales : 6 activités + 3 outils, hors parcours
    simulations-a-venir.html           emplacements réservés aux simulations non encore publiées (inactifs)
    chapitres/<id>.html                page d'un chapitre : prérequis, niveaux, activités, compétences
    diagnostics/<slug>.html            page d'un diagnostic : test, résultats, export
    simulations/*.html                 les 44 simulations publiées sous noms propres (sources non modifiées)
    simulations/pictos/*.svg           9 pictogrammes GHS utilisés par la simulation Chimie CAP
    ressources/*.html                  les 9 ressources générales (copies des sources, remplacements locaux)
    enseignant/index.html              espace enseignant (mode d'emploi)
    enseignant/analyse-evaluations.html  application Analyse des évaluations (copie de WebApp)
    data/simulations.json              manifeste des simulations (noms source et public, tailles, empreintes, vignettes)
    data/parcours.json                 manifeste des parcours (sans les réponses des diagnostics)
    data/ressources.json               manifeste des ressources générales
    data/emplacements.json             manifeste public des emplacements réservés (copie structurée)
    assets/portail.css, portail.js     styles et interactions du portail (thème « Affiche éditoriale »)
    assets/avenir.css, avenir.js       page « Simulations à venir » : styles et filtre par matière
    assets/diagnostic.css, diagnostic.js  styles et moteur des diagnostics
    assets/fonts/*.woff2, OFL-*.txt, LISEZMOI.md  polices locales Fira Sans, Fira Sans Condensed, JetBrains Mono
    assets/favicon.svg, marque.svg, vignettes/*.webp, vignettes/ressources/*.webp, og-image.png
    assets/vendor/tailwind-play.js     Tailwind local pour la ressource Douane bayésienne
    outils/build_site.py               générateur du site (Python 3, bibliothèque standard)
    outils/veille.py                   veille : versions plus récentes et autres HTML
    outils/catalogue.json              activités : titres, descriptions, tags, marques, sources
    outils/parcours.json               classes, matières, chapitres, niveaux, prérequis
    outils/ressources.json             ressources générales : groupes, textes, sources, remplacements
    outils/emplacements.json           emplacements réservés (source de la page « Simulations à venir », tenue par l'équipe contenu)
    outils/diagnostics/*.json          banques d'items des diagnostics
    README.md, docs/README-detaille.md, LICENSE, .nojekyll, .gitignore, favicon.ico (racine)

Le dossier **tests/** (recette locale Playwright, captures, rapports, veille) n'est pas versionné.

## Mettre à jour le site

### Sources des simulations

- La **sélection publiée** est la liste des 44 activités de <code>outils/catalogue.json</code> ; par défaut le build prend leur fichier à la racine de :
  /home/jeanpat/Documents/LycéePro/2026-2027/Simulations/PUBLICATION_GITHUB
  Les sous-dossiers <code>bad/</code> et <code>Retravailler/</code> ne sont pas publiés. Le README.md et le MANIFESTE.json de ce dossier décrivent l'inventaire complet (70 fichiers) et ne reflètent pas le tri : ne pas s'y fier.
- Chaque simulation du catalogue peut pointer une **source** précise (champ <code>source</code>, relatif à la racine LycéePro 2026-2027) et une **version** ; sinon le build prend le fichier racine PUBLICATION_GITHUB. Fonctions Partie 1 pointe ainsi la dernière version de travail <code>_Seconde BP/Maths/Fonctions_Partie1_Lecture_graphique/simulation reviewer/2BP_Ma_Fonctions_Partie1LectureGraphique_Sim_v11GLM53.html</code> (version <code>v11GLM53</code>), publiée sous son nom public propre <code>2bp-fonctions-lecture-graphique.html</code>.
- La simulation **2CAP Automatismes** pointe la version validée <code>_2CAP/Maths/Automatismes/simulation/2CAP_Ma_Automatismes_CalculMental_Sim.html</code> (six modules d'entraînement, ancienne qualité « à refaire » remplacée le 28/12) tout en conservant l'identifiant interne <code>2CAP_Ma_Automatismes_Sim</code> utilisé par les diagnostics et la vignette. L'ancien simulateur « ×10 ×100 ×1000 » n'est plus publié ; son ancienne URL est retirée.
- La simulation **Multiplication rapide — méthode des cercles** (chapitre 1CAP Automatismes, nouveau niveau 2) reprend à l'identique la version GOOD <code>Simulations/GOOD/GitHub20260825/GOOD_maths_CAP-Automatismes_SPEEDMATH_G_Qwen_html_20260823_oy6e7l0fk.html</code> (38 239 o), copiée dans <code>PUBLICATION_GITHUB/1CAP_Ma_SpeedMaths_Sim.html</code> et <code>_1CAP/Maths/Automatismes/simulation/1CAP_Ma_SpeedMaths_Sim.html</code>. La source n'est pas modifiée : elle conserve son interface néon d'origine (le chapitre, la carte et la vignette restent en thème B).
- Les simulations **Monty Hall** et **Chevalier de Méré** (chapitre Fluctuations d'échantillonnage) et **Statistique à une variable** (chapitre 2nde BP) pointent leurs sources dans <code>_Seconde BP/Maths/</code> : <code>Fluctuations_frequence_selon_les_echantillons_probabilites/simulation/2BP_Ma_FluctuationsFrequenceSelonEchantillonsProbabilites_Sim_MontyHall.html</code>, <code>Fluctuations_frequence_selon_les_echantillons_probabilites/simulation/2BP_Ma_FluctuationsFrequenceSelonEchantillonsProbabilites_Sim_ChevalierMere.html</code> et <code>Statistique_a_une_variable/simulation/2BP_Ma_StatistiqueVariable_Sim.html</code>. Elles ne figurent pas dans PUBLICATION_GITHUB et les sources ne sont pas modifiées.
- Les simulations **Proportionnalité et pourcentages** (chapitre 1CAP Proportionnalité, niveaux 1-2) et **Le drone de ronde** (chapitre 1CAP Coordonnées et algorithmique, niveau 2 ; les missions 1 et 2 y sont réunies depuis task-50) pointent respectivement <code>_1CAP/Maths/Proportionnalite/simulation/1CAP_Ma_Proportionnalite_Sim_v2.html</code> (v2 ; l'ancien fichier bad de 5 359 o n'est pas publié) et <code>_1CAP/Maths/Algorithmique_et_programmation/simulation/1CAP_Ma_DroneRonde_Sim.html</code>.
- La simulation **Repasser en bleu** (chapitre 1CAP Coordonnées et algorithmique, niveau 1) pointe <code>_1CAP/Maths/Algorithmique_et_programmation/simulation/1CAP_Ma_RepasserEnBleu_Sim.html</code>, publiée sous <code>1cap-repasser-en-bleu.html</code> : grille 6×6, trajet rouge (0,0)→(3,0)→(3,3)→(6,3), retour bleu par les points de contrôle, blocs Codablock (coordonnées, stylo, durées).
- La simulation **Graphique de proportionnalité** (chapitre 1CAP Proportionnalité, niveau 3 « Représentation graphique ») pointe <code>_1CAP/Maths/Proportionnalite/simulation/1CAP_Ma_ProportionnaliteGraphique_Sim.html</code>, publiée sous <code>1cap-proportionnalite-graphique.html</code> : tableau → nuage de points → droite passant par l'origine, lecture du coefficient, d'une image ou d'un antécédent, et contraste avec une situation non proportionnelle. Le niveau n4 « Formules, triangle et dimensions » est une autre activité ; le niveau n5 relève de la cointervention.
- La simulation **Formules, triangle et dimensions** (chapitre 1CAP Proportionnalité, niveau 4) pointe <code>_1CAP/Maths/Proportionnalite/simulation/1CAP_Ma_FormulesDimensions_Sim.html</code>, publiée sous <code>1cap-formules-triangle-dimensions.html</code> : méthode du triangle, équation ax = b, grandeurs d, v, t, équation aux dimensions et conversions.
- La simulation **Unité de passage, débit et densité** (chapitre 1CAP Proportionnalité, niveau 5 « Cointervention ») pointe <code>_1CAP/Maths/Cointervention/simulation/1CAP_Ma_CoInterventionUP_Sim.html</code>, publiée sous <code>1cap-cointervention-up-debit-densite.html</code> : unités de passage requises/offertes, débit, temps d'évacuation, densité et jauge d'une fanzone, conformité ERP et tableur.
- La simulation **Étude statistique** (chapitre 1CAP Statistique) pointe <code>_1CAP/Maths/Statistique_a_une_variable/simulation/1CAP_Ma_StatistiqueVariable_Sim.html</code> (source explicite, non copiée dans PUBLICATION_GITHUB), publiée sous <code>1cap-etude-statistique.html</code>. Elle charge des polices Google Fonts de façon facultative et ne comporte pas de tableur interactif.
- La simulation **Tableur — main courante** (chapitre 1CAP Statistique, niveau 4) pointe <code>_1CAP/Maths/Tableur/simulation/1CAP_Ma_Tableur_Sim.html</code>, publiée sous <code>1cap-tableur-main-courante.html</code> : main courante de 120 événements, formules SOMME/COUNTIF/MOYENNE, fréquences, pourcentages et évolution (120 → 135 → 150).
- La simulation **2CAP Fonctions — Lire une courbe, pas à pas** pointe <code>_2CAP/Maths/Fonctions/simulation/2CAP_Ma_Fonctions_LectureGraphique_Sim.html</code> (chapitre 2CAP Fonctions, n1/n2 ; distincte des fonctions 2nde BP).
- La simulation **Douane — vols sous contrôle** pointe <code>_2CAP/Maths/Probabilites/simulation/2CAP_Ma_Probabilites_Douane_Sim.html</code> (chapitre 2CAP Probabilités, n2/n3 ; données réelles Eurostat 2024 et contexte DIPA 2024, contrôles modélisés). Le chapitre 2CAP Probabilités réemploie en fréquences les simulations 2BP **Anniversaires**, **Monty Hall** et **Chevalier de Méré** (sources <code>_Seconde BP/Maths/</code> inchangées).
- Les **cinq chapitres de sciences 2CAP** (Mécanique 70, Chimie 72, Thermique 74, Acoustique 76, Optique 78 ; 10 niveaux, 10 activités) pointent neuf sources refondues <code>_2CAP/Sciences/&lt;Module&gt;/simulation/CAP_Sc_*_Sim.html</code> via le champ <code>source</code> (variante A : IDs internes <code>2CAP_Sc_*_Sim</code>, noms de sources <code>CAP_Sc_*_Sim</code> ; le build publie neuf noms propres <code>cap-*.html</code>) et, pour le niveau 2 de mécanique, la source optionnelle <code>_2CAP/Sciences/Mecanique/simulation/2CAP_Sc_Mecanique_Archimede_Sim.html</code> publiée sous <code>2cap-poussee-archimede.html</code>. Le détail des consignes, des ouvertures hors BO et des réserves (Thermique n2 et Acoustique n2 en approfondissement, Optique n3 en consolidation ; Mécanique : Archimède en prolongement hors programme non évalué, référentiel non évalué) figure dans <code>tests/sciences-integration-textes.md</code> (document de travail non versionné). 2CAP Sciences conserve trois emplacements « À venir » : électricité, sécurité, alarme &amp; feu.
- La simulation **Poussée d'Archimède** (chapitre 2CAP Mécanique, niveau 2 « Pour aller plus loin : poussée d'Archimède (hors programme) ») pointe <code>_2CAP/Sciences/Mecanique/simulation/2CAP_Sc_Mecanique_Archimede_Sim.html</code>, publiée sous <code>2cap-poussee-archimede.html</code> : poids dans l'air, poids apparent, poussée, volume immergé et conditions de flottaison. Prolongement facultatif hors programme, non évalué.
- Les trois chapitres **Terminale BP Maths** (Statistiques à deux variables 125, Fonctions polynômes de degré 3 127, Bac + — logarithme décimal et exponentielle de base 10 129 ; un niveau chacun) pointent trois sources dans <code>_Terminale BP/Maths/</code> : <code>Statistiques_a_deux_variables/simulation/TermBP_Ma_StatistiquesDeuxVariables_Sim.html</code>, <code>Fonctions_polynomes_de_degre_3/simulation/TermBP_Ma_FonctionsPolynomesDegre3_Sim.html</code> et <code>HORS PROGRAMMES/Fonctions_exponentielles_et_logarithme_decimal/simulation/TermBP_Ma_BacPlusLogExpBase10_Sim.html</code>. Le titre « Bac + » est conservé à la demande ; le contenu (fonctions exponentielles et logarithme décimal) figure au BO de Terminale. Les sciences Terminale BP restent aux ordres 130/140/150.
- Les autres HTML trouvés dans l'arbre (versions de travail, Tmp, BAD) sont recensés par la veille mais **ne sont pas publiés** sans validation. Les 6 activités de <code>CANDIDATES Novembre 2026</code> et 3 outils de <code>GOOD</code> sont publiés séparément comme **ressources générales** (voir ci-dessous).
- La simulation **Chimie CAP** référence des pictogrammes GHS (<code>pictos/GHS-pictogram-*.svg</code>) ; les 9 SVG sont versionnés dans <code>simulations/pictos/</code>, copiés depuis <code>Simulations/GOOD/CAP_Chimie-A/pictos/</code> (LycéePro). Si le dossier <code>simulations/</code> est recréé de zéro, les recopier depuis cette source.

### Noms de fichiers publics

Les sources gardent leur nomenclature (niveau, matière, séquence, livrable) ; le site publie chaque simulation sous un nom de fichier propre, en minuscules et tirets, défini par le champ <code>fichier_public</code> de <code>outils/catalogue.json</code>. Le champ <code>fichier</code> reste l'identifiant de l'activité (nom de la source par défaut ; résolution, synchronisation des marques) ; les identifiants internes (data-id, vignettes, parcours, diagnostics) ne changent pas. Quand une activité pointe une autre source via <code>source</code>, seul le fichier effectivement publié change. Correspondance actuelle :

| Source (LycéePro) | Nom public |
|---|---|
| 1CAP_Ma_Automatismes_Eval.html | 1cap-automatismes-maths-evaluation.html |
| 1CAP_Ma_SpeedMaths_Sim.html | 1cap-speedmaths-multiplication-rapide.html |
| 1CAP_Ma_DroneRonde_Sim.html | 1cap-drone-de-ronde.html |
| 1CAP_Ma_RepasserEnBleu_Sim.html | 1cap-repasser-en-bleu.html |
| 1CAP_Ma_ProportionnaliteGraphique_Sim.html | 1cap-proportionnalite-graphique.html |
| 1CAP_Ma_FormulesDimensions_Sim.html | 1cap-formules-triangle-dimensions.html |
| 1CAP_Ma_CoInterventionUP_Sim.html | 1cap-cointervention-up-debit-densite.html |
| 1CAP_Ma_Proportionnalite_Sim.html | 1cap-proportionnalite-pourcentages.html |
| 1CAP_Ma_StatistiqueVariable_Sim.html | 1cap-etude-statistique.html |
| 1CAP_Ma_Tableur_Sim.html | 1cap-tableur-main-courante.html |
| 1CAP_Ma_Fractions_Sim.html | 1cap-mission-fractions.html |
| 1CAP_Ma_ResolutionProblemePremierDegre_Sim.html | 1cap-equaquest-jeu-et-balance.html |
| 1CAP_Sc_Chimie_Sim.html | 1cap-chimie-exploration-interactive.html |
| 2CAP_Ma_Automatismes_CalculMental_Sim.html (source ; ID interne 2CAP_Ma_Automatismes_Sim) | 2cap-automatismes-calcul-mental.html |
| 2CAP_Ma_Automatismes_Eval.html | 2cap-automatismes-agent-de-securite-evaluation.html |
| 2CAP_Ma_Fonctions_LectureGraphique_Sim.html | 2cap-fonctions-lecture-graphique.html |
| 2CAP_Ma_Probabilites_Douane_Sim.html | 2cap-douane-vols-sous-controle.html |
| 2CAP_Ma_ResolutionProblemePremierDegre_Sim.html | 2cap-equaquest-jeu-et-balance.html |
| CAP_Sc_Mecanique_Chariot_Sim.html (source ; ID interne 2CAP_Sc_Mecanique_Chariot_Sim) | cap-mecanique-charge-chariot.html |
| 2CAP_Sc_Mecanique_Archimede_Sim.html (source ; ID interne 2CAP_Sc_Mecanique_Archimede_Sim) | 2cap-poussee-archimede.html |
| CAP_Sc_Chimie_Buanderie_Sim.html (source ; ID interne 2CAP_Sc_Chimie_Buanderie_Sim) | cap-chimie-buanderie-ph-dilution.html |
| CAP_Sc_Thermique_Cuisine_Sim.html (source ; ID interne 2CAP_Sc_Thermique_Cuisine_Sim) | cap-thermique-cuisine-pedagogique.html |
| CAP_Sc_Thermique_VoirChaleur_Sim.html (source ; ID interne 2CAP_Sc_Thermique_VoirChaleur_Sim) | cap-thermique-voir-la-chaleur.html |
| CAP_Sc_Acoustique_AuditSonore_Sim.html (source ; ID interne 2CAP_Sc_Acoustique_AuditSonore_Sim) | cap-acoustique-audit-sonore.html |
| CAP_Sc_Acoustique_OndesAlarmes_Sim.html (source ; ID interne 2CAP_Sc_Acoustique_OndesAlarmes_Sim) | cap-acoustique-diapason-alarme.html |
| CAP_Sc_Optique_Reflexion_Sim.html (source ; ID interne 2CAP_Sc_Optique_Reflexion_Sim) | cap-optique-reflexion-miroir.html |
| CAP_Sc_Optique_Lumiere_Sim.html (source ; ID interne 2CAP_Sc_Optique_Lumiere_Sim) | cap-optique-lumiere-bassin-prisme-rvb.html |
| CAP_Sc_Optique_JeuLumiere_Sim.html (source ; ID interne 2CAP_Sc_Optique_JeuLumiere_Sim) | cap-optique-ronde-de-la-lumiere.html |
| 2BP_Ma_FonctionsPartie1LectureGraphique_Sim.html | 2bp-fonctions-lecture-graphique.html |
| 2BP_Ma_FonctionsPartie2AspectAlgebrique_Sim.html | 2bp-fonctions-chute-libre.html |
| 2BP_Ma_FluctuationsFrequence_Sim_Anniversaires.html | 2bp-paradoxe-des-anniversaires.html |
| 2BP_Ma_ResolutionProblemePremierDegre_Sim.html | 2bp-equaquest-jeu-et-balance.html |
| 2BP_Ma_FluctuationsFrequenceSelonEchantillonsProbabilites_Sim_MontyHall.html (source ; ID interne 2BP_Ma_FluctuationsFrequence_Sim_MontyHall) | 2bp-monty-hall.html |
| 2BP_Ma_FluctuationsFrequenceSelonEchantillonsProbabilites_Sim_ChevalierMere.html (source ; ID interne 2BP_Ma_FluctuationsFrequence_Sim_ChevalierMere) | 2bp-chevalier-de-mere.html |
| 2BP_Ma_StatistiqueVariable_Sim.html | 2bp-statistique-a-une-variable.html |
| TermBP_Ma_DerivationNbreDerive_Sim.html | termbp-derivation-montagne-aux-formules.html |
| TermBP_Ma_Probabilites_Sim.html | termbp-probabilites-conditionnelles.html |
| TermBP_Ma_SuitesNumeriques_Sim.html | termbp-suites-geometriques.html |
| TermBP_Ma_StatistiquesDeuxVariables_Sim.html | termbp-statistiques-deux-variables.html |
| TermBP_Ma_FonctionsPolynomesDegre3_Sim.html | termbp-fonctions-polynomes-degre-3.html |
| TermBP_Ma_BacPlusLogExpBase10_Sim.html | termbp-bac-plus-log-exp-base-10.html |
| TermBP_Sc_ChimiePH_Sim.html | termbp-dosage-ph-metrique.html |
| TermBP_Sc_ChimieSynthesesOrganiques_Sim.html | termbp-esterification-saponification-analyse.html |
| TermBP_Sc_ElectriciteEnergieElectrique_Sim.html | termbp-piles-energie-electrique.html |

Les anciens noms de fichiers (par exemple <code>2BP_Ma_FonctionsPartie1LectureGraphique_Sim.html</code>) ne sont plus publiés : seuls les noms publics ci-dessus sont servis. Les fichiers sources dans LycéePro ne sont pas renommés.

### Procédure

Prérequis : Python 3, sans dépendance à installer. Les commandes se lancent depuis la racine du dépôt.

1. Mettre à jour la simulation dans la source (ou ajouter un champ <code>source</code> dans <code>outils/catalogue.json</code> pour une version de travail).
2. Pour une nouvelle simulation ou un nouveau chapitre : compléter <code>outils/catalogue.json</code> (titre, thème, description, tags, marque, source éventuelle, et <code>fichier_public</code> : nom propre en minuscules et tirets, unique, terminé par <code>.html</code>) et <code>outils/parcours.json</code> (chapitre, niveaux, activités, prérequis). Pour un diagnostic : compléter <code>outils/diagnostics/&lt;id&gt;.json</code>.
3. Reconstruire :

       python3 outils/build_site.py --source "/home/jeanpat/Documents/LycéePro/2026-2027/Simulations/PUBLICATION_GITHUB" --lycee-root "/home/jeanpat/Documents/LycéePro/2026-2027" --sync-marques

   Options : <code>--source</code> (dossier de publication), <code>--lycee-root</code> (racine pour résoudre les champs source), <code>--date AAAA-MM-JJ</code>, <code>--sync-marques</code> (relit marques.txt et favoris.txt de la source pour mettre à jour le catalogue). Le build valide les contrats, copie les simulations dans <code>simulations/</code> sous leur nom public (`fichier_public`), régénère les pages et les manifestes, et échoue explicitement en cas d'incohérence (fichier sans entrée, chapitre vide, activité inconnue, question mal formée…).
4. Vérifier en local :

       python3 -m http.server 8000

   puis ouvrir http://localhost:8000/ (accueil, chapitres, diagnostics, activités, ressources générales, espace enseignant).
5. Committer et pousser sur <code>main</code> : GitHub Pages redéploie le site automatiquement (quelques dizaines de secondes).

### Veille des versions

    python3 outils/veille.py

Compare les sources retenues aux autres HTML de l'arbre LycéePro (dossiers simulation, simulation reviewer, Tmp ; Archives, DEBUG, bak et superseded exclus), signale tout fichier plus récent que la source retenue et recense les HTML hors sélection (BAD récents, brouillons, versions de travail ; les CANDIDATES publiés comme ressources générales y figurent pour traçabilité). Rapport : <code>tests/veille.md</code> et <code>tests/veille.json</code>. La veille ne publie rien automatiquement.

### Simulations à venir (emplacements réservés)

- Source : <code>outils/emplacements.json</code> (tenu par l'équipe contenu ; le build ne le modifie pas). Il décrit 29 emplacements dans 8 sections (5 classes : 1CAP, 2CAP, 2BP, 1BP en préparation, TermBP) avec titre, objectif, modules du BO, capacités, connaissances et, le cas échéant, <code>chapitre_publie</code> / <code>chapitre_slug</code>. Seul l'emplacement <code>2cap-ma-fonctions</code> pointe vers un chapitre publié. Après l'activation des cinq chapitres de sciences 2CAP (task-40/41), il reste trois emplacements 2CAP Sciences (électricité, sécurité, alarme &amp; feu) et six emplacements 1CAP Sciences. Les deux emplacements Terminale BP Maths ont été retirés (section <code>termbp-ma</code> supprimée) ; il reste deux emplacements Terminale BP Sciences.
- Le build valide ce fichier (identifiants, classes, matières, listes, chapitre publié existant), génère <code>simulations-a-venir.html</code> et le manifeste <code>data/emplacements.json</code>, et ajoute les liens depuis la navigation, le pied de page et un encart de l'accueil. Les cartes sont inactives (« Espace réservé »), sans lien vers une simulation ; un filtre Maths/Sciences et des ancres par classe facilitent la lecture. La page n'entre pas dans <code>outils/parcours.json</code>.
- Mise à jour : éditer <code>outils/emplacements.json</code> puis relancer le build (procédure ci-dessus). Le champ <code>note</code> porte les réserves (groupements CAP, 1re Bac Pro en préparation, 2nde Bac Pro Sciences non référencée, aucune date de publication). Retirer un emplacement de ce fichier dès qu'une simulation est publiée.

### Marques de l'enseignant

<code>marques.txt</code> fait foi ; <code>favoris.txt</code> complète les fichiers absents. Valeurs : favori, important, urgent, ou « - ». Seul **favori** est affiché sur le site (étoile ★ et filtre « Sélection ») ; **important** (« à vérifier ») et **urgent** (« à corriger en priorité ») restent dans <code>data/simulations.json</code> et ne sont jamais montrés publiquement.

### Vignettes

Les vignettes sont facultatives : si <code>assets/vignettes/&lt;id&gt;.webp</code> existe, la carte l'affiche ; sinon un visuel de repli prend le relais. Format conseillé : 16:10, 720×450, WebP, moins de 60 Ko. Après un changement de version d'une simulation, refaire sa vignette.

### Ressources générales

- Catalogue : <code>outils/ressources.json</code> (groupes Activités générales / Outils, titres, descriptions, tags, niveaux, sources, remplacements, astuces).
- Sources : <code>Simulations/CANDIDATES Novembre 2026/</code> (NOVA, TRIAGE, Menteurs & probabilités, Douane bayésienne, Jeu de la vie, Probas conditionnelles — révisions) et <code>Simulations/GOOD/</code> (Boulier, Règle à calcul 01 et 02), relatives à la racine LycéePro.
- Le build copie chaque source dans <code>ressources/&lt;fichier&gt;</code> en appliquant les remplacements éventuels (Douane : CDN Tailwind → <code>assets/vendor/tailwind-play.js</code>), génère <code>data/ressources.json</code> et <code>ressources.html</code>. Les vignettes sont <code>assets/vignettes/ressources/&lt;id&gt;.webp</code> (720×450), sinon le visuel de repli s'affiche.
- À ne pas confondre avec les 44 activités du parcours : les ressources générales ne sont rattachées à aucun chapitre et ne sont pas suivies par les diagnostics.

### Application Analyse des évaluations

Le build copie <code>WebApp/Analyse_Evaluations/index.html</code> (LycéePro) vers <code>enseignant/analyse-evaluations.html</code> s'il est accessible ; sinon la copie versionnée est conservée. Pour mettre à jour l'application sur le site : mettre à jour la source dans LycéePro puis relancer le build (ou copier le fichier manuellement).

## Diagnostics : format, calcul et export

- Banques d'items : <code>outils/diagnostics/*.json</code> (schéma dans la spécification de travail ; questions QCM, vrai/faux, numérique ou texte court, compétences, explications, remédiations).
- Pour chaque compétence : score = bonnes réponses / questions, pourcentage, niveau de maîtrise parmi MI (maîtrise insuffisante), MF (fragile), MS1, MS2, MS3, TBM (très bonne maîtrise), seuils 40 / 60 / 75 / 88 / 96 % (modifiables dans le fichier du diagnostic).
- Export d'une copie : format <code>copie-sim/1</code> compatible avec Analyse des évaluations (champs <code>eleve</code>, <code>classe</code>, <code>chapitre</code>, <code>questions[]</code> avec <code>reponse_choisie</code>, <code>bonne_reponse</code>, <code>correct</code>, <code>hash</code>, <code>hash_reponse</code>, clés <code>cle_hash</code> et <code>cle_reponses</code>), plus un fichier de clé .txt optionnel. Le calcul reprend celui des simulations d'évaluation existantes (djb2) ; l'import dans l'application est vérifié par la recette (statut « validé »).
- Les réponses et explications sont présentes dans la page (test formatif, non sécurisé) ; elles ne figurent pas dans les manifestes publics.
- **Validation** : les diagnostics sont marqués « pilote » ; faire relire les énoncés, réponses et barèmes par l'enseignant avant usage officiel. Les items sont originaux et ne recopient pas les fiches de remédiation AP.
- **Données** : un diagnostic ne demande qu'un « nom ou code élève » et une classe, utilisés uniquement dans le fichier exporté ; aucune donnée n'est transmise. Pour la Phase 2 (login), le principe retenu est un code personnel par élève généré à partir des listes de classes, sans e-mail ni mot de passe pour les élèves.

## Évolution prévue (hors Phase 1)

- **Phase 2 — login et suivi** : codes classe + code personnel, compte enseignant par lien magique, backend (Supabase UE ou hébergeur français, ou comptes Chamilo/ENT), progression persistante, tableau de bord, exports ; conformité RGPD/AIPD pour mineurs ; pilote dans une classe. Décision d'hébergement et de politique de données requise avant mise en œuvre.
- **Phase 3 — monitoring IA** : d'abord un socle déterministe (maîtrise par compétence, prérequis, recommandations, alertes) et un assistant enseignant pseudonymisé (fournisseur UE ou modèle local) ; plus tard, aides et parcours adaptatifs côté élève, avec garde-fous (pas de décision automatisée à fort impact, transparence, RGPD, AI Act). L'application Analyse des évaluations et son assistant LLM optionnel sont le point de départ.
- **Phase 4 — produit commercial** : à envisager seulement après validation de l'usage en classe ; piste la plus crédible : outil B2B pour lycées professionnels (diagnostic + remédiation + suivi) plutôt qu'un clone généraliste de Brilliant. Prérequis : licence commerciale (le contenu actuel est en CC BY-NC 4.0), droits sur les ressources de remédiation AP, conformité, paiements et support.

## Données, vie privée, accessibilité

- Aucun cookie de suivi, aucun traceur, aucune requête réseau tierce sur le portail et les diagnostics ; seules 4 ressources générales chargent des polices Google Fonts de façon facultative. Pas de données d'élèves stockées sur un serveur en Phase 1.
- Les exports de diagnostic sont des fichiers locaux ; l'application Analyse des évaluations stocke ses données dans le navigateur du poste enseignant. Ne pas versionner de copies d'élèves dans ce dépôt.
- Accessibilité : structure sémantique, navigation clavier, focus visibles, contrastes AA, filtres aria-pressed, compteurs aria-live, respect de prefers-reduced-motion, feuille de style d'impression. Signaler tout problème d'accessibilité via une issue.

## Licence et crédits

Sauf mention contraire, les contenus de ce dépôt (site, parcours, diagnostics, textes) sont diffusés sous licence **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.fr)** : utilisation, modification et partage libres à des fins **non commerciales** (enseignement, formation), avec attribution. Toute utilisation commerciale nécessite une licence spécifique.

Attribution : **SMS — SimMathsSciences** · Lycée des Métiers — Maths & Sciences, 2026-2027.

Les simulations sont l'œuvre de leur auteur ; les diagnostics et parcours ont été rédigés pour ce projet à partir des programmes officiels et des documents pédagogiques de l'enseignant. Les ressources générales (jeux, révisions, outils) proviennent des supports de l'enseignant et sont publiées avec son accord ; les polices Google Fonts et Tailwind restent soumises à leurs licences respectives. Les fiches de remédiation AP issues d'un dossier de formation (2023) ont servi d'inspiration pour les diagnostics ; elles ne sont pas republiées. Les marques et noms tiers appartiennent à leurs propriétaires.

Le portail embarque localement **Fira Sans**, **Fira Sans Condensed** (© The Mozilla Foundation, Telefonica S.A., Carrois Corporate GbR et bBox Type GmbH) et **JetBrains Mono** (© The JetBrains Mono Project Authors), sous licence SIL Open Font License 1.1 ; les licences complètes et les notes de sous-ensemble sont dans assets/fonts/.

Pour signaler une erreur ou proposer une amélioration : ouvrir une *issue* dans l'onglet Issues du dépôt.
