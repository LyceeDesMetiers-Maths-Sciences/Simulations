#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Générateur du site « Parcours — Maths & Sciences ».

Python 3, bibliothèque standard uniquement. Construit un site statique
(GitHub Pages, racine du dépôt) à partir de :
  - outils/catalogue.json        activités (simulations) et textes du site
  - outils/parcours.json         classes, matières, chapitres, niveaux, prérequis
  - outils/diagnostics/*.json    banques d'items des diagnostics
  - sources des simulations      --source (défaut PUBLICATION_GITHUB) + --lycee-root
  - WebApp/Analyse_Evaluations/index.html (copiée dans enseignant/)

Pages générées : index.html, activites.html, chapitres/<id>.html,
diagnostics/<slug>.html, data/simulations.json, data/parcours.json,
simulations/<fichier_public> (noms publics propres), enseignant/analyse-evaluations.html.

Le script n'écrase jamais les sources (assets/, outils/, enseignant/index.html,
README, LICENSE, favicon.ico, vignettes…). Codes de sortie : 0 si tout va bien,
1 en cas d'erreur de validation ou de source manquante.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import math
import re
import shutil
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CHEMIN_CATALOGUE = RACINE / "outils" / "catalogue.json"
CHEMIN_PARCOURS = RACINE / "outils" / "parcours.json"
CHEMIN_RESSOURCES = RACINE / "outils" / "ressources.json"
CHEMIN_EMPLACEMENTS = RACINE / "outils" / "emplacements.json"
DOSSIER_DIAGNOSTICS = RACINE / "outils" / "diagnostics"
SOURCE_DEFAUT = Path("/home/jeanpat/Documents/LycéePro/2026-2027/Simulations/PUBLICATION_GITHUB")
LYCEE_DEFAUT = Path("/home/jeanpat/Documents/LycéePro/2026-2027")
DOSSIER_SIMULATIONS = RACINE / "simulations"
DOSSIER_RESSOURCES = RACINE / "ressources"
DOSSIER_DATA = RACINE / "data"
DOSSIER_VIGNETTES = RACINE / "assets" / "vignettes"
APP_ANALYSE_SOURCE = Path("WebApp") / "Analyse_Evaluations" / "index.html"
APP_ANALYSE_CIBLE = RACINE / "enseignant" / "analyse-evaluations.html"

ORDRE_DIAGNOSTICS = ["diag-algebre", "diag-x10", "diag-unites"]
CHAMPS_SITE = [
    "nom", "etablissement", "baseline", "slogan", "intro", "annee",
    "depot", "url", "licence", "licence_url", "credit",
]
MARQUES_VALIDES = {"favori", "important", "urgent", ""}
TYPES_QUESTIONS = ("qcm", "numerique", "vrai_faux", "texte")
MOIS_LONGS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
MOIS_COURTS = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
]
RE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RE_FICHIER_PUBLIC = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.html$")
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ErreurBuild(Exception):
    """Erreur bloquante : arrête le build avec un message clair."""


# ---------------------------------------------------------------------------
# Utilitaires généraux
# ---------------------------------------------------------------------------

def avertir(message: str) -> None:
    print(f"Avertissement : {message}", file=sys.stderr)


def e(texte) -> str:
    """Échappe pour insertion dans du HTML (texte ou attribut)."""
    return html.escape(str(texte), quote=True)


def fr(texte: str) -> str:
    """Typographie française : espaces insécables avant : ; ! ? et dans les guillemets."""
    texte = str(texte)
    texte = texte.replace(" :", "\u00a0:").replace(" ;", "\u00a0;")
    texte = texte.replace(" !", "\u00a0!").replace(" ?", "\u00a0?")
    texte = texte.replace("« ", "«\u00a0").replace(" »", "\u00a0»")
    return texte


def tx(texte) -> str:
    """Échappe puis applique la typographie française."""
    return fr(e(texte))


def normaliser_texte(texte) -> str:
    """Minuscules, sans accents, ponctuation → espaces ; × → x ; pour la recherche."""
    s = str(texte).lower()
    s = s.replace("œ", "oe").replace("æ", "ae").replace("×", "x")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def slugifier(texte: str) -> str:
    return normaliser_texte(texte).replace(" ", "-")


def date_fr(iso: str, court: bool = False) -> str:
    d = dt.date.fromisoformat(iso)
    if court:
        return f"{d.day} {MOIS_COURTS[d.month - 1]} {d.year}"
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {MOIS_LONGS[d.month - 1]} {d.year}"


def poids_ko(octets: int) -> str:
    ko = octets / 1024
    if ko < 10:
        valeur = f"{ko:.1f}".replace(".", ",")
    else:
        valeur = f"{round(ko):,}".replace(",", "\u202f")
    return f"{valeur}\u00a0Ko"


def pluriel(n: int, singulier: str, pluriel_: str | None = None) -> str:
    return singulier if n <= 1 else (pluriel_ or singulier + "s")


def tronquer(texte: str, limite: int = 170) -> str:
    texte = " ".join(str(texte).split())
    if len(texte) <= limite:
        return texte
    coupe = texte[:limite - 1].rsplit(" ", 1)[0]
    return coupe.rstrip(",;:.") + "…"


def json_pour_script(donnees) -> str:
    """JSON sûr à l'intérieur d'une balise <script>."""
    brut = json.dumps(donnees, ensure_ascii=False, indent=2)
    return brut.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def decouper_camel(mot: str) -> str:
    mot = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", mot)
    mot = re.sub(r"(?<=[A-Za-z])(?=[0-9])", " ", mot)
    return mot


def charger_json(chemin: Path, libelle: str):
    try:
        texte = chemin.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ErreurBuild(f"{libelle} introuvable : {chemin}")
    except OSError as exc:
        raise ErreurBuild(f"Impossible de lire {libelle} ({chemin}) : {exc}")
    try:
        return json.loads(texte)
    except json.JSONDecodeError as exc:
        raise ErreurBuild(f"{libelle} : JSON invalide ({chemin}, ligne {exc.lineno}, colonne {exc.colno}) : {exc.msg}")


def echapper_url(url: str, libelle: str) -> list[str]:
    errs = []
    if not isinstance(url, str) or not url.strip():
        errs.append(f"site.{libelle} : chaîne non vide attendue")
    elif not re.match(r"^https?://", url):
        errs.append(f"site.{libelle} : URL http(s) attendue (reçu : {url!r})")
    return errs


# ---------------------------------------------------------------------------
# Chargement et validation des contrats
# ---------------------------------------------------------------------------

def valider_catalogue(cat) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    if not isinstance(cat, dict):
        return ["outils/catalogue.json : un objet JSON est attendu"], warns
    for cle in ("site", "niveaux", "matieres", "livrables", "simulations"):
        if cle not in cat:
            errs.append(f"outils/catalogue.json : clé « {cle} » manquante")
    if errs:
        return errs, warns

    site = cat["site"]
    if not isinstance(site, dict):
        errs.append("outils/catalogue.json : site doit être un objet")
    else:
        for cle in CHAMPS_SITE:
            val = site.get(cle)
            if not isinstance(val, str) or not val.strip():
                errs.append(f"outils/catalogue.json : site.{cle} manquant ou vide")
        for cle in ("depot", "url", "licence_url"):
            if isinstance(site.get(cle), str) and site.get(cle).strip():
                errs.extend(echapper_url(site[cle], cle))

    def valider_reference(nom: str, cles: tuple[str, ...], requis: bool = True) -> dict:
        valeurs = cat.get(nom)
        codes: dict = {}
        if not isinstance(valeurs, list) or (requis and not valeurs):
            errs.append(f"outils/catalogue.json : {nom} doit être une liste non vide")
            return codes
        for i, item in enumerate(valeurs):
            if not isinstance(item, dict):
                errs.append(f"outils/catalogue.json : {nom}[{i}] doit être un objet")
                continue
            for cle in cles:
                if not isinstance(item.get(cle), str) or not item.get(cle, "").strip():
                    errs.append(f"outils/catalogue.json : {nom}[{i}].{cle} manquant ou vide")
            code = item.get("code")
            if isinstance(code, str) and code:
                if code in codes:
                    errs.append(f"outils/catalogue.json : code « {code} » dupliqué dans {nom}")
                codes[code] = item
        return codes

    niveaux = valider_reference("niveaux", ("code", "libelle", "court"))
    matieres = valider_reference("matieres", ("code", "libelle", "etiquette"))
    livrables = valider_reference("livrables", ("code", "libelle", "pluriel"))

    sims = cat.get("simulations")
    if not isinstance(sims, list) or not sims:
        errs.append("outils/catalogue.json : simulations doit être une liste non vide")
        return errs, warns
    vus: set[str] = set()
    vus_publics: set[str] = set()
    for i, sim in enumerate(sims):
        ou = f"outils/catalogue.json : simulations[{i}]"
        if not isinstance(sim, dict):
            errs.append(f"{ou} doit être un objet")
            continue
        fichier = sim.get("fichier")
        if not isinstance(fichier, str) or not fichier.strip():
            errs.append(f"{ou}.fichier manquant")
        else:
            if "/" in fichier or "\\" in fichier or ".." in fichier:
                errs.append(f"{ou}.fichier doit être un simple nom de fichier (reçu : {fichier!r})")
            elif not fichier.lower().endswith(".html"):
                errs.append(f"{ou}.fichier doit se terminer par .html (reçu : {fichier!r})")
            if fichier in vus:
                errs.append(f"outils/catalogue.json : fichier « {fichier} » en double")
            vus.add(fichier)
        fichier_public = sim.get("fichier_public")
        if not isinstance(fichier_public, str) or not fichier_public.strip():
            errs.append(f"{ou}.fichier_public manquant")
        elif not RE_FICHIER_PUBLIC.match(fichier_public):
            errs.append(
                f"{ou}.fichier_public doit respecter le motif [a-z0-9]+(-[a-z0-9]+)*\\.html (reçu : {fichier_public!r})"
            )
        else:
            if "/" in fichier_public or "\\" in fichier_public or ".." in fichier_public:
                errs.append(f"{ou}.fichier_public doit être un simple nom de fichier (reçu : {fichier_public!r})")
            if fichier_public in vus_publics:
                errs.append(f"outils/catalogue.json : fichier_public « {fichier_public} » en double")
            vus_publics.add(fichier_public)
        for cle in ("titre", "theme", "description"):
            if not isinstance(sim.get(cle), str) or not sim.get(cle, "").strip():
                errs.append(f"{ou}.{cle} manquant ou vide")
        tags = sim.get("tags")
        if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
            errs.append(f"{ou}.tags doit être une liste de chaînes non vides")
        elif not (3 <= len(tags) <= 6):
            warns.append(f"{ou}.tags : {len(tags)} mot(s)-clé(s) (3 à 6 attendus)")
        if "marque" not in sim:
            errs.append(f"{ou}.marque manquant (favori | important | urgent | \"\")")
        elif sim.get("marque") not in MARQUES_VALIDES:
            errs.append(f"{ou}.marque invalide : {sim.get('marque')!r} (attendu : favori | important | urgent | \"\")")
        if "source" in sim and sim["source"] is not None:
            if not isinstance(sim["source"], str) or not sim["source"].strip():
                errs.append(f"{ou}.source doit être un chemin relatif non vide")
            elif Path(sim["source"]).is_absolute():
                errs.append(f"{ou}.source doit être relatif à la racine LycéePro (reçu : {sim['source']!r})")
        if "version" in sim and sim["version"] is not None and not isinstance(sim["version"], str):
            errs.append(f"{ou}.version doit être une chaîne ou null")
    # Un nom public ne doit pas masquer le nom source d'une autre entrée (traçabilité, téléchargements).
    sources = {s.get("fichier") for s in sims if isinstance(s, dict) and isinstance(s.get("fichier"), str)}
    for sim in sims:
        if not isinstance(sim, dict):
            continue
        fp = sim.get("fichier_public")
        if isinstance(fp, str) and fp in sources and fp != sim.get("fichier"):
            errs.append(
                f"outils/catalogue.json : fichier_public « {fp} » entre en collision avec le nom source d'une autre simulation"
            )
    return errs, warns


def parser_marques(source: Path) -> tuple[dict[str, str], set[str], list[str]]:
    """Lit marques.txt et favoris.txt. Retourne (marques, favoris, avertissements)."""
    warns: list[str] = []
    marques: dict[str, str] = {}
    favoris: set[str] = set()
    f_marques = source / "marques.txt"
    f_favoris = source / "favoris.txt"
    if not f_marques.is_file():
        raise ErreurBuild(f"marques.txt introuvable dans la source : {f_marques}")
    for i, ligne in enumerate(f_marques.read_text(encoding="utf-8").splitlines(), 1):
        brute = ligne.strip()
        if not brute or brute.startswith("#"):
            continue
        morceaux = brute.split("\t") if "\t" in brute else brute.split(None, 1)
        if len(morceaux) < 2:
            warns.append(f"marques.txt, ligne {i} : format inattendu, ligne ignorée")
            continue
        fichier, valeur = morceaux[0].strip(), morceaux[1].strip().lower()
        if valeur in ("-", "aucune", "none", ""):
            valeur = ""
        if valeur not in MARQUES_VALIDES:
            warns.append(f"marques.txt, ligne {i} : marque inconnue {valeur!r}, ligne ignorée")
            continue
        marques[fichier] = valeur
    if f_favoris.is_file():
        for ligne in f_favoris.read_text(encoding="utf-8").splitlines():
            brute = ligne.strip()
            if not brute or brute.startswith("#"):
                continue
            favoris.add(brute.split()[0])
    return marques, favoris, warns


def synchroniser_marques(cat: dict, source: Path, fichiers_source: list[str]) -> tuple[bool, list[str]]:
    """Met à jour catalogue['simulations'][*]['marque'] depuis marques.txt/favoris.txt."""
    warns: list[str] = []
    marques, favoris, w = parser_marques(source)
    warns.extend(w)
    connus = set(fichiers_source)
    modifies = 0
    for sim in cat["simulations"]:
        fichier = sim["fichier"]
        if fichier not in connus:
            warns.append(f"marque non synchronisée (fichier absent de la source) : {fichier}")
            continue
        if fichier in marques:
            nouvelle = marques[fichier]
        elif fichier in favoris:
            nouvelle = "favori"
        else:
            nouvelle = ""
        if sim.get("marque", "") != nouvelle:
            sim["marque"] = nouvelle
            modifies += 1
    return modifies > 0, warns


def valider_diagnostic(d, nom_fichier: str, ids_sims: set[str], codes_niveaux: set[str]) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    ou = f"outils/diagnostics/{nom_fichier}"
    if not isinstance(d, dict):
        return [f"{ou} : objet JSON attendu"], warns
    for cle in ("id", "slug", "titre", "sous_titre", "description", "matiere", "classes",
                "classe_export", "duree_min", "statut", "consignes", "seuils",
                "competences", "questions"):
        if cle not in d:
            errs.append(f"{ou} : champ « {cle} » manquant")
    if errs:
        return errs, warns
    champ = "id"
    if not isinstance(d["id"], str) or not d["id"].strip():
        errs.append(f"{ou}.id : chaîne non vide attendue")
    if not isinstance(d["slug"], str) or not RE_SLUG.match(d["slug"] or ""):
        errs.append(f"{ou}.slug : minuscules, chiffres et tirets attendus (reçu : {d['slug']!r})")
    for cle in ("titre", "sous_titre", "description", "classe_export", "statut"):
        if not isinstance(d[cle], str) or not d[cle].strip():
            errs.append(f"{ou}.{cle} : chaîne non vide attendue")
    if d["matiere"] not in ("Ma", "Sc", "Trans"):
        errs.append(f"{ou}.matiere : code invalide {d['matiere']!r} (Ma, Sc ou Trans)")
    classes = d["classes"]
    if not isinstance(classes, list) or not classes:
        errs.append(f"{ou}.classes : liste non vide attendue")
    else:
        for c in classes:
            if c not in codes_niveaux:
                errs.append(f"{ou}.classes : classe inconnue {c!r}")
    if not isinstance(d["duree_min"], (int, float)) or isinstance(d["duree_min"], bool) or d["duree_min"] <= 0:
        errs.append(f"{ou}.duree_min : nombre positif attendu")
    if not isinstance(d["consignes"], list) or not all(isinstance(x, str) and x.strip() for x in d["consignes"]):
        errs.append(f"{ou}.consignes : liste de chaînes non vides attendue")

    # Seuils
    seuils = d["seuils"]
    seuils_ok = True
    if not isinstance(seuils, list) or not seuils:
        errs.append(f"{ou}.seuils : liste non vide attendue")
        seuils_ok = False
    else:
        codes_seuils: set[str] = set()
        precedent = None
        for i, s in enumerate(seuils):
            if not isinstance(s, dict):
                errs.append(f"{ou}.seuils[{i}] : objet attendu")
                seuils_ok = False
                continue
            for cle in ("code", "libelle"):
                if not isinstance(s.get(cle), str) or not s.get(cle, "").strip():
                    errs.append(f"{ou}.seuils[{i}].{cle} : chaîne non vide attendue")
                    seuils_ok = False
            mn = s.get("min")
            if not isinstance(mn, (int, float)) or isinstance(mn, bool) or not (0 <= mn <= 100):
                errs.append(f"{ou}.seuils[{i}].min : nombre entre 0 et 100 attendu")
                seuils_ok = False
                continue
            if s.get("code") in codes_seuils:
                errs.append(f"{ou}.seuils : code « {s.get('code')} » en double")
            codes_seuils.add(s.get("code"))
            if precedent is not None and mn <= precedent:
                errs.append(f"{ou}.seuils : les min doivent être strictement croissants (seuils[{i}] = {mn} après {precedent})")
                seuils_ok = False
            precedent = mn
        if seuils and isinstance(seuils[0], dict) and seuils[0].get("min") != 0:
            errs.append(f"{ou}.seuils : le premier seuil doit avoir min = 0")
            seuils_ok = False

    # Compétences
    comp_ids: set[str] = set()
    comps = d["competences"]
    if not isinstance(comps, list) or not comps:
        errs.append(f"{ou}.competences : liste non vide attendue")
        comps = []
    else:
        if not (3 <= len(comps) <= 8):
            warns.append(f"{ou} : {len(comps)} compétence(s) (5 à 6 attendues)")
        for i, c in enumerate(comps):
            if not isinstance(c, dict):
                errs.append(f"{ou}.competences[{i}] : objet attendu")
                continue
            cid = c.get("id")
            if not isinstance(cid, str) or not cid.strip():
                errs.append(f"{ou}.competences[{i}].id manquant")
                continue
            if cid in comp_ids:
                errs.append(f"{ou}.competences : id « {cid} » en double")
            comp_ids.add(cid)
            if not isinstance(c.get("libelle"), str) or not c.get("libelle", "").strip():
                errs.append(f"{ou}.competences[{i}].libelle manquant")
            if not isinstance(c.get("description", ""), str):
                errs.append(f"{ou}.competences[{i}].description doit être une chaîne")
            rem = c.get("remediations", {})
            if rem is None:
                rem = {}
            if not isinstance(rem, dict):
                errs.append(f"{ou}.competences[{i}].remediations doit être un objet")
                continue
            act = rem.get("activites", [])
            if not isinstance(act, list):
                errs.append(f"{ou}.competences[{i}].remediations.activites doit être une liste")
            else:
                for a in act:
                    if not isinstance(a, str) or a not in ids_sims:
                        errs.append(f"{ou}.competences[{i}].remediations.activites : activité inconnue {a!r}")
            notes = rem.get("notes", [])
            if not isinstance(notes, list) or not all(isinstance(x, str) for x in notes):
                errs.append(f"{ou}.competences[{i}].remediations.notes doit être une liste de chaînes")

    # Questions
    questions = d["questions"]
    qids: set[str] = set()
    questions_par_comp: dict[str, int] = {cid: 0 for cid in comp_ids}
    if not isinstance(questions, list) or not questions:
        errs.append(f"{ou}.questions : liste non vide attendue")
        questions = []
    for i, q in enumerate(questions):
        qo = f"{ou}.questions[{i}]"
        if not isinstance(q, dict):
            errs.append(f"{qo} : objet attendu")
            continue
        qid = q.get("id")
        if not isinstance(qid, str) or not qid.strip():
            errs.append(f"{qo}.id manquant")
        elif qid in qids:
            errs.append(f"{ou}.questions : id de question « {qid} » en double")
        else:
            qids.add(qid)
        comp = q.get("competence")
        if comp not in comp_ids:
            errs.append(f"{qo}.competence inconnue : {comp!r}")
        else:
            questions_par_comp[comp] = questions_par_comp.get(comp, 0) + 1
        qtype = q.get("type")
        if qtype not in TYPES_QUESTIONS:
            errs.append(f"{qo}.type invalide : {qtype!r} (qcm, numerique, vrai_faux ou texte)")
        if not isinstance(q.get("enonce"), str) or not q.get("enonce", "").strip():
            errs.append(f"{qo}.enonce manquant")
        if "explication" in q and not isinstance(q["explication"], str):
            errs.append(f"{qo}.explication doit être une chaîne")
        if qtype == "qcm":
            choix = q.get("choix")
            rep = q.get("reponse")
            if not isinstance(choix, list) or not (2 <= len(choix) <= 4):
                errs.append(f"{qo}.choix : liste de 2 à 4 propositions attendue")
            else:
                if not all(isinstance(c, str) and c.strip() for c in choix):
                    errs.append(f"{qo}.choix : chaînes non vides attendues")
                if len(set(choix)) != len(choix):
                    errs.append(f"{qo}.choix : propositions en double")
                if not isinstance(rep, int) or isinstance(rep, bool) or not (0 <= rep < len(choix)):
                    errs.append(f"{qo}.reponse : index valide attendu (0 à {len(choix) - 1})")
        elif qtype == "numerique":
            rep = q.get("reponse")
            tol = q.get("tolerance")
            if not isinstance(rep, (int, float)) or isinstance(rep, bool) or not math.isfinite(rep):
                errs.append(f"{qo}.reponse : nombre attendu")
            if not isinstance(tol, (int, float)) or isinstance(tol, bool) or tol < 0 or not math.isfinite(tol):
                errs.append(f"{qo}.tolerance : nombre >= 0 attendu")
            if "unite" in q and not isinstance(q["unite"], str):
                errs.append(f"{qo}.unite doit être une chaîne")
        elif qtype == "vrai_faux":
            if not isinstance(q.get("reponse"), bool):
                errs.append(f"{qo}.reponse : booléen true/false attendu")
        elif qtype == "texte":
            reponses = q.get("reponses")
            if not isinstance(reponses, list) or not reponses or not all(isinstance(r, str) and r.strip() for r in reponses):
                errs.append(f"{qo}.reponses : liste non vide de chaînes non vides attendue")
            elif len({normaliser_texte(r) for r in reponses}) != len({r for r in reponses}):
                warns.append(f"{qo}.reponses : formes normalisées en double")
    for cid, n in questions_par_comp.items():
        if n == 0:
            errs.append(f"{ou}.competences : la compétence « {cid} » n'a aucune question")
        elif n < 2:
            warns.append(f"{ou} : la compétence « {cid} » n'a qu'une question (2 au moins attendues)")
    return errs, warns


def valider_parcours(parcours: dict, ids_sims: set[str], ids_diags: set[str],
                     niveaux_catalogue: dict, matieres_catalogue: dict,
                     classes_attendues: dict) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    ou = "outils/parcours.json"
    if not isinstance(parcours, dict):
        return [f"{ou} : objet JSON attendu"], warns
    for cle in ("classes", "matieres", "chapitres"):
        if cle not in parcours:
            errs.append(f"{ou} : clé « {cle} » manquante")
    if errs:
        return errs, warns

    classes = parcours["classes"]
    codes_classes: list[str] = []
    if not isinstance(classes, list) or not classes:
        errs.append(f"{ou}.classes : liste non vide attendue")
    else:
        for i, c in enumerate(classes):
            co = f"{ou}.classes[{i}]"
            if not isinstance(c, dict):
                errs.append(f"{co} : objet attendu")
                continue
            code = c.get("code")
            if code not in niveaux_catalogue:
                errs.append(f"{co}.code inconnu du catalogue : {code!r}")
            elif code in codes_classes:
                errs.append(f"{ou}.classes : code « {code} » en double")
            else:
                codes_classes.append(code)
            for cle in ("libelle", "court"):
                if not isinstance(c.get(cle), str) or not c.get(cle, "").strip():
                    errs.append(f"{co}.{cle} : chaîne non vide attendue")
            if "accroche" in c and not isinstance(c["accroche"], str):
                errs.append(f"{co}.accroche doit être une chaîne")
            elif not c.get("accroche"):
                warns.append(f"{co}.accroche absente")
        for code, attendu in classes_attendues.items():
            if code not in codes_classes:
                warns.append(f"{ou}.classes : la classe « {code} » ({attendu}) n'est pas publiée dans le parcours")

    matieres = parcours["matieres"]
    codes_matieres: list[str] = []
    if not isinstance(matieres, list) or not matieres:
        errs.append(f"{ou}.matieres : liste non vide attendue")
    else:
        for i, m in enumerate(matieres):
            mo = f"{ou}.matieres[{i}]"
            if not isinstance(m, dict):
                errs.append(f"{mo} : objet attendu")
                continue
            code = m.get("code")
            if code not in matieres_catalogue:
                errs.append(f"{mo}.code inconnu du catalogue : {code!r}")
            elif code in codes_matieres:
                errs.append(f"{ou}.matieres : code « {code} » en double")
            else:
                codes_matieres.append(code)
            for cle in ("libelle", "etiquette"):
                if not isinstance(m.get(cle), str) or not m.get(cle, "").strip():
                    errs.append(f"{mo}.{cle} : chaîne non vide attendue")

    chapitres = parcours["chapitres"]
    ids_chapitres: set[str] = set()
    activites_utilisees: set[str] = set()
    if not isinstance(chapitres, list) or not chapitres:
        errs.append(f"{ou}.chapitres : liste non vide attendue")
        return errs, warns
    for i, ch in enumerate(chapitres):
        co = f"{ou}.chapitres[{i}]"
        if not isinstance(ch, dict):
            errs.append(f"{co} : objet attendu")
            continue
        cid = ch.get("id")
        if not isinstance(cid, str) or not RE_SLUG.match(cid or ""):
            errs.append(f"{co}.id : minuscules, chiffres et tirets attendus (reçu : {cid!r})")
        elif cid in ids_chapitres:
            errs.append(f"{ou}.chapitres : id « {cid} » en double")
        else:
            ids_chapitres.add(cid)
            if isinstance(ch.get("classe"), str) and isinstance(ch.get("matiere"), str):
                attendu = f"{ch['classe'].lower()}-{ch['matiere'].lower()}-"
                if not cid.startswith(attendu):
                    warns.append(f"{co}.id « {cid} » : préfixe « {attendu} » attendu (classe-matière)")
        if ch.get("classe") not in codes_classes:
            errs.append(f"{co}.classe inconnue dans parcours.classes : {ch.get('classe')!r}")
        if ch.get("matiere") not in codes_matieres:
            errs.append(f"{co}.matiere inconnue dans parcours.matieres : {ch.get('matiere')!r}")
        for cle in ("titre", "resume"):
            if not isinstance(ch.get(cle), str) or not ch.get(cle, "").strip():
                errs.append(f"{co}.{cle} : chaîne non vide attendue")
        if "competences" in ch:
            if not isinstance(ch["competences"], list) or not all(isinstance(x, str) and x.strip() for x in ch["competences"]):
                errs.append(f"{co}.competences : liste de chaînes non vides attendue")
        if "ordre" not in ch:
            warns.append(f"{co} ({cid}) : champ ordre absent, ordre d'apparition utilisé")
        elif not isinstance(ch["ordre"], (int, float)) or isinstance(ch["ordre"], bool):
            errs.append(f"{co}.ordre : nombre attendu")
        prereq = ch.get("prerequis", [])
        if not isinstance(prereq, list):
            errs.append(f"{co}.prerequis : liste d'ids de diagnostics attendue")
        else:
            if len(set(prereq)) != len(prereq):
                warns.append(f"{co}.prerequis : diagnostics en double")
            for p in prereq:
                if p not in ids_diags:
                    errs.append(f"{co}.prerequis : diagnostic inconnu {p!r}")
        niveaux = ch.get("niveaux")
        if not isinstance(niveaux, list) or not niveaux:
            errs.append(f"{co}.niveaux : au moins un niveau est attendu")
            continue
        ids_niveaux: set[str] = set()
        for j, niv in enumerate(niveaux):
            no = f"{co}.niveaux[{j}]"
            if not isinstance(niv, dict):
                errs.append(f"{no} : objet attendu")
                continue
            nid = niv.get("id", f"n{j + 1}")
            if not isinstance(nid, str) or not nid.strip():
                errs.append(f"{no}.id manquant")
            elif nid in ids_niveaux:
                errs.append(f"{co}.niveaux : id « {nid} » en double")
            else:
                ids_niveaux.add(nid)
            if not isinstance(niv.get("titre"), str) or not niv.get("titre", "").strip():
                errs.append(f"{no}.titre : chaîne non vide attendue")
            if not isinstance(niv.get("objectif"), str) or not niv.get("objectif", "").strip():
                errs.append(f"{no}.objectif : chaîne non vide attendue")
            if "consigne" in niv and not isinstance(niv["consigne"], str):
                errs.append(f"{no}.consigne doit être une chaîne")
            act = niv.get("activites")
            if not isinstance(act, list) or not act:
                errs.append(f"{no}.activites : au moins une activité est attendue")
                continue
            if len(set(act)) != len(act):
                warns.append(f"{no}.activites : activité en double dans le même niveau")
            for a in act:
                if a not in ids_sims:
                    errs.append(f"{no}.activites : activité inconnue du catalogue (ou source introuvable) : {a!r}")
                else:
                    activites_utilisees.add(a)
    non_utilisees = sorted(ids_sims - activites_utilisees)
    if non_utilisees:
        warns.append("activités du catalogue non utilisées dans un chapitre : " + ", ".join(non_utilisees))
    return errs, warns



# ---------------------------------------------------------------------------
# Résolution des sources, vignettes et données du site
# ---------------------------------------------------------------------------

CHAMPS_SIM_PUBLICS = [
    "id", "fichier", "fichier_public", "href", "titre", "theme", "description", "tags",
    "niveau", "niveau_libelle", "matiere", "matiere_libelle",
    "livrable", "livrable_libelle", "marque", "favori", "octets",
    "sha256", "mtime", "vignette", "source", "version",
]


def detecter_vignette(identifiant: str) -> str | None:
    for ext in ("webp", "jpg", "jpeg", "png"):
        p = DOSSIER_VIGNETTES / f"{identifiant}.{ext}"
        if p.is_file():
            return f"assets/vignettes/{p.name}"
    return None


def texte_recherche_sim(rec: dict, sim_cat: dict, niveau: dict, matiere: dict, livrable: dict) -> str:
    morceaux = [
        rec["titre"], rec["theme"], rec["description"], *rec["tags"],
        niveau["code"], niveau["libelle"], niveau["court"],
        matiere["code"], matiere["libelle"], matiere["etiquette"],
        livrable["code"], livrable["libelle"], livrable["pluriel"],
    ]
    for part in rec["id"].split("_"):
        morceaux.append(part)
        morceaux.append(decouper_camel(part))
    return normaliser_texte(" ".join(morceaux))


def resoudre_simulations(cat: dict, source_dir: Path, lycee_root: Path) -> list[dict]:
    """Résout et vérifie les sources des simulations. Lève ErreurBuild si bloquant."""
    if not source_dir.is_dir():
        raise ErreurBuild(f"Dossier source introuvable : {source_dir}")
    niveaux = {n["code"]: n for n in cat["niveaux"]}
    matieres = {m["code"]: m for m in cat["matieres"]}
    livrables = {l["code"]: l for l in cat["livrables"]}
    rang_niveau = {n["code"]: i for i, n in enumerate(cat["niveaux"])}
    rang_matiere = {m["code"]: i for i, m in enumerate(cat["matieres"])}
    fichiers_racine = sorted(
        p.name for p in source_dir.iterdir() if p.is_file() and p.suffix.lower() == ".html"
    )
    noms_catalogue = {s["fichier"] for s in cat["simulations"]}
    sans_entree = [f for f in fichiers_racine if f not in noms_catalogue]
    if sans_entree:
        raise ErreurBuild(
            "Fichier(s) HTML de la source sans entrée dans outils/catalogue.json : "
            + ", ".join(sans_entree)
            + ". Ajoutez une entrée (titre, thème, description, tags, marque) avant de reconstruire."
        )
    erreurs: list[str] = []
    records: list[dict] = []
    for rang, sim in enumerate(cat["simulations"]):
        fichier = sim["fichier"]
        stem = fichier[:-5]
        parts = stem.split("_")
        if len(parts) < 4:
            erreurs.append(f"{fichier} : nom inattendu (motif Niveau_Matiere_Sequence_Livrable[_Sujet].html attendu)")
            continue
        code_niveau, code_matiere = parts[0], parts[1]
        code_livrable = next((p for p in parts[2:] if p in livrables), None)
        if code_niveau not in niveaux:
            erreurs.append(f"{fichier} : niveau inconnu {code_niveau!r} (catalogue.niveaux)")
            continue
        if code_matiere not in matieres:
            erreurs.append(f"{fichier} : matière inconnue {code_matiere!r} (catalogue.matieres)")
            continue
        if code_livrable is None:
            erreurs.append(f"{fichier} : livrable introuvable dans le nom (attendu : {', '.join(livrables)})")
            continue
        niveau, matiere, livrable = niveaux[code_niveau], matieres[code_matiere], livrables[code_livrable]
        if sim.get("source"):
            chemin = lycee_root / sim["source"]
        else:
            chemin = source_dir / fichier
        if not chemin.is_file():
            avertir(f"source introuvable pour « {fichier} » ({chemin}) : activité ignorée")
            continue
        try:
            octets_bytes = chemin.read_bytes()
            stat = chemin.stat()
        except OSError as exc:
            erreurs.append(f"{fichier} : lecture impossible ({chemin}) : {exc}")
            continue
        try:
            source_relative = chemin.resolve().relative_to(lycee_root.resolve()).as_posix()
        except ValueError:
            if sim.get("source"):
                source_relative = sim["source"]
            else:
                try:
                    source_relative = chemin.resolve().relative_to(source_dir.resolve()).as_posix()
                except ValueError:
                    source_relative = chemin.name
        mtime = dt.datetime.fromtimestamp(stat.st_mtime).date().isoformat()
        marque = sim.get("marque", "")
        fichier_public = sim["fichier_public"]
        rec = {
            "id": stem,
            "fichier": fichier,
            "fichier_public": fichier_public,
            "href": f"simulations/{fichier_public}",
            "titre": sim["titre"],
            "theme": sim["theme"],
            "description": sim["description"],
            "tags": list(sim["tags"]),
            "niveau": niveau["code"],
            "niveau_libelle": niveau["libelle"],
            "matiere": matiere["code"],
            "matiere_libelle": matiere["libelle"],
            "livrable": livrable["code"],
            "livrable_libelle": livrable["libelle"],
            "marque": marque,
            "favori": marque == "favori",
            "octets": len(octets_bytes),
            "sha256": hashlib.sha256(octets_bytes).hexdigest(),
            "mtime": mtime,
            "vignette": detecter_vignette(stem),
            "source": source_relative,
            "version": sim.get("version") or None,
            "_chemin_source": str(chemin),
            "_rang": rang,
            "_rang_niveau": rang_niveau[code_niveau],
            "_rang_matiere": rang_matiere[code_matiere],
            "_niveau": niveau,
            "_matiere": matiere,
            "_livrable": livrable,
        }
        rec["_poids"] = poids_ko(rec["octets"])
        rec["_date_courte"] = date_fr(rec["mtime"], court=True)
        rec["_recherche"] = texte_recherche_sim(rec, sim, niveau, matiere, livrable)
        rec["_motif"] = int(hashlib.sha1(stem.encode("utf-8")).hexdigest()[:8], 16) % 3
        records.append(rec)
    if erreurs:
        raise ErreurBuild("Erreurs dans les simulations :\n  - " + "\n  - ".join(erreurs))
    if not records:
        raise ErreurBuild("Aucune simulation exploitable : vérifiez --source et outils/catalogue.json.")
    records.sort(key=lambda r: (r["_rang_niveau"], r["_rang_matiere"], r["_rang"]))
    return records


def sim_public(rec: dict) -> dict:
    return {cle: rec[cle] for cle in CHAMPS_SIM_PUBLICS}


def charger_diagnostics(dossier: Path, ids_sims: set[str], codes_niveaux: set[str]) -> list[dict]:
    if not dossier.is_dir():
        raise ErreurBuild(f"Dossier des diagnostics introuvable : {dossier}")
    fichiers = sorted(p for p in dossier.glob("*.json") if p.is_file())
    if not fichiers:
        raise ErreurBuild(f"Aucune banque de diagnostics (*.json) dans {dossier}")
    erreurs: list[str] = []
    warns: list[str] = []
    diags: list[dict] = []
    for f in fichiers:
        try:
            d = charger_json(f, "banque de diagnostics")
        except ErreurBuild as exc:
            erreurs.append(str(exc))
            continue
        errs, w = valider_diagnostic(d, f.name, ids_sims, codes_niveaux)
        erreurs.extend(errs)
        warns.extend(w)
        if not errs:
            diags.append(d)
    vus_id: dict[str, str] = {}
    vus_slug: dict[str, str] = {}
    for d in diags:
        if d["id"] in vus_id:
            erreurs.append(f"diagnostics : id « {d['id']} » en double ({vus_id[d['id']]} et {d['slug']})")
        vus_id[d["id"]] = d["slug"]
        if d["slug"] in vus_slug:
            erreurs.append(f"diagnostics : slug « {d['slug']} » en double ({vus_slug[d['slug']]} et {d['id']})")
        vus_slug[d["slug"]] = d["id"]
    if erreurs:
        raise ErreurBuild("Erreurs dans les diagnostics :\n  - " + "\n  - ".join(erreurs))
    for w in warns:
        avertir(w)
    rang = {ident: i for i, ident in enumerate(ORDRE_DIAGNOSTICS)}
    diags.sort(key=lambda d: (rang.get(d["id"], len(ORDRE_DIAGNOSTICS)), d["id"]))
    if len(diags) != 3:
        avertir(f"{len(diags)} diagnostic(s) trouvé(s) (3 attendus en Phase 1)")
    for i, d in enumerate(diags):
        d["_numero"] = i + 1
        d["_href"] = f"diagnostics/{d['slug']}.html"
        d["_nb_questions"] = len(d["questions"])
        d["_nb_competences"] = len(d["competences"])
        d["_matiere_libelle"] = {"Ma": "Maths", "Sc": "Sciences", "Trans": "Transversal"}.get(d["matiere"], d["matiere"])
        d["_matiere_etiquette"] = {"Ma": "Mathématiques", "Sc": "Sciences", "Trans": "Transversal"}.get(d["matiere"], d["matiere"])
        d["_couleur"] = {"Ma": "ma", "Sc": "sc", "Trans": "trans"}.get(d["matiere"], "ma")
        d["_seuils"] = d["seuils"]
        d["_competences"] = d["competences"]
        d["_classes"] = d["classes"]
    return diags


def charger_parcours(parcours: dict, sims: list[dict], diags: list[dict], cat: dict) -> dict:
    ids_sims = {s["id"]: s for s in sims}
    ids_diags = {d["id"]: d for d in diags}
    niveaux_catalogue = {n["code"]: n for n in cat["niveaux"]}
    matieres_catalogue = {m["code"]: m for m in cat["matieres"]}
    classes_attendues = {s["niveau"]: s["niveau_libelle"] for s in sims}
    classes_attendues = {code: niveaux_catalogue[code]["libelle"] for code in classes_attendues if code in niveaux_catalogue}
    errs, warns = valider_parcours(parcours, set(ids_sims), set(ids_diags), niveaux_catalogue, matieres_catalogue, classes_attendues)
    for d in diags:
        for c in d["classes"]:
            if c not in {cl["code"] for cl in parcours.get("classes", []) if isinstance(cl, dict)}:
                warns.append(f"diagnostic {d['id']} : classe conseillée « {c} » absente du parcours")
        if d["slug"] not in {d["slug"] for d in diags}:
            pass
    for w in warns:
        avertir(w)
    if errs:
        raise ErreurBuild("Erreurs dans outils/parcours.json :\n  - " + "\n  - ".join(errs))

    classes = parcours["classes"]
    matieres = parcours["matieres"]
    classes_par_code = {c["code"]: c for c in classes}
    matieres_par_code = {m["code"]: m for m in matieres}
    rang_classe = {c["code"]: i for i, c in enumerate(classes)}
    rang_matiere = {m["code"]: i for i, m in enumerate(matieres)}

    chapitres: list[dict] = []
    for i, ch in enumerate(parcours["chapitres"]):
        ordre = ch.get("ordre", i + 1)
        classe = classes_par_code[ch["classe"]]
        matiere = matieres_par_code[ch["matiere"]]
        prerequis = [ids_diags[p] for p in ch.get("prerequis", [])]
        niveaux = []
        activites_vues: list[str] = []
        contient_favori = False
        for j, niv in enumerate(ch["niveaux"]):
            activites = [ids_sims[a] for a in niv["activites"]]
            for a in activites:
                if a["id"] not in activites_vues:
                    activites_vues.append(a["id"])
                if a["favori"]:
                    contient_favori = True
            niveaux.append({
                "id": niv.get("id", f"n{j + 1}"),
                "numero": j + 1,
                "titre": niv["titre"],
                "objectif": niv["objectif"],
                "consigne": niv.get("consigne", "") or "",
                "activites": activites,
            })
        rec = {
            "id": ch["id"],
            "href": f"chapitres/{ch['id']}.html",
            "classe": classe["code"],
            "classe_libelle": classe["libelle"],
            "classe_court": classe["court"],
            "matiere": matiere["code"],
            "matiere_libelle": matiere["libelle"],
            "matiere_etiquette": matiere["etiquette"],
            "titre": ch["titre"],
            "resume": ch["resume"],
            "ordre": ordre,
            "prerequis": prerequis,
            "competences": list(ch.get("competences", [])),
            "niveaux": niveaux,
            "activites": [ids_sims[a] for a in activites_vues],
            "contient_favori": contient_favori,
            "_classe": classe,
            "_matiere": matiere,
            "_rang_classe": rang_classe[classe["code"]],
            "_rang_matiere": rang_matiere[matiere["code"]],
            "_rang": i,
        }
        morceaux = [
            rec["titre"], rec["resume"],
            classe["code"], classe["libelle"], classe["court"],
            matiere["code"], matiere["libelle"], matiere["etiquette"],
            *[p["titre"] for p in prerequis],
            *[p["sous_titre"] for p in prerequis],
        ]
        for niv in niveaux:
            morceaux.append(niv["titre"])
            for a in niv["activites"]:
                morceaux += [a["titre"], a["theme"]]
        rec["_recherche"] = normaliser_texte(" ".join(morceaux))
        chapitres.append(rec)

    chapitres.sort(key=lambda c: (c["_rang_classe"], c["_rang_matiere"], c["ordre"], c["titre"]))
    # numérotation, favoris, navigation précédent/suivant dans la classe
    par_classe: dict[str, list[dict]] = {}
    for ch in chapitres:
        par_classe.setdefault(ch["classe"], []).append(ch)
    for code, liste in par_classe.items():
        for k, ch in enumerate(liste, 1):
            ch["_numero_classe"] = k
            ch["_nb_classe"] = len(liste)
            ch["_precedent"] = liste[k - 2] if k - 2 >= 0 else None
            ch["_suivant"] = liste[k] if k < len(liste) else None

    # diagnostics : chapitres utilisateurs + remédiations résolues
    for d in diags:
        d["_chapitres"] = [ch for ch in chapitres if d["id"] in [p["id"] for p in ch["prerequis"]]]
        d["_classes_libelles"] = [
            (classes_par_code.get(c) or niveaux_catalogue[c]) for c in d["classes"] if c in classes_par_code or c in niveaux_catalogue
        ]
        d["_competences_resolues"] = []
        for comp in d["competences"]:
            rem = comp.get("remediations") or {}
            act = [ids_sims[a] for a in rem.get("activites", []) if a in ids_sims]
            d["_competences_resolues"].append({
                "id": comp["id"],
                "libelle": comp["libelle"],
                "description": comp.get("description", ""),
                "activites": act,
                "notes": list(rem.get("notes", [])),
            })
    return {"classes": classes, "matieres": matieres, "chapitres": chapitres, "diagnostics": diags}


# ---------------------------------------------------------------------------
# Contexte du site et helpers de rendu
# ---------------------------------------------------------------------------

def construire_contexte(site: dict, date_iso: str) -> dict:
    nom = site["nom"]
    if "—" in nom:
        marque_nom, marque_sous = [x.strip() for x in nom.split("—", 1)]
    else:
        marque_nom, marque_sous = nom, site["etablissement"]
    url_base = site["url"].rstrip("/") + "/"
    og_image = (RACINE / "assets" / "og-image.png").is_file()
    return {
        "site": site,
        "date_iso": date_iso,
        "date_fr": date_fr(date_iso),
        "date_fr_courte": date_fr(date_iso, court=True),
        "url_base": url_base,
        "og_image": og_image,
        "favicon_ico": (RACINE / "favicon.ico").is_file(),
        "marque_nom": marque_nom,
        "marque_sous": marque_sous,
        "annee": site.get("annee", ""),
    }


def prefixe_pour(chemin: str) -> str:
    return "../" * (len(Path(chemin).parts) - 1)


def mots_couleur(texte: str) -> str:
    """Échappe un texte en colorant Maths / Sciences / & (pour le hero et la marque)."""
    out = []
    for m in re.split(r"(Maths|Sciences|&)", texte):
        if m == "Maths":
            out.append('<span class="mot-maths">Maths</span>')
        elif m == "Sciences":
            out.append('<span class="mot-sciences">Sciences</span>')
        elif m == "&":
            out.append('<span class="mot-et">&amp;</span>')
        else:
            out.append(e(m))
    return "".join(out)


def url_absolue(ctx: dict, chemin: str) -> str:
    return ctx["url_base"] + chemin.lstrip("/")



# ---------------------------------------------------------------------------
# Petits composants HTML
# ---------------------------------------------------------------------------

ICONES = {
    "externe": '<path d="M5.5 3.5h7v7M12.5 3.5l-9 9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "telecharger": '<path d="M8 2.2v8m0 0 3-3m-3 3-3-3M2.5 12.8h11" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "fleche": '<path d="M2.5 8h10.5m0 0-4-4m4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "gauche": '<path d="M10 3.5 5.5 8l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "droite": '<path d="M6 3.5 10.5 8 6 12.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "horloge": '<circle cx="8" cy="8" r="5.8" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 4.8V8l2.2 1.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
    "check": '<path d="M2.6 8.4 6.3 12l7.1-8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    "croix": '<path d="M3.5 3.5l9 9m0-9-9 9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    "loupe": '<circle cx="7" cy="7" r="4.4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m10.4 10.4 3.3 3.3" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    "liste": '<path d="M5.5 4h8M5.5 8h8M5.5 12h8M2.4 4h.2M2.4 8h.2M2.4 12h.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    "etoile": '<path d="m8 1.9 1.9 4 4.4.6-3.2 3 .8 4.4L8 11.8l-3.9 2.1.8-4.4-3.2-3 4.4-.6z" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round"/>',
    "imprimer": '<path d="M4.5 6V2.5h7V6M4.5 11.5H3a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v3.5a1 1 0 0 1-1 1h-1.5M4.5 9.5h7v4h-7z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
    "refaire": '<path d="M13 8a5 5 0 1 1-1.6-3.7M13 2.6v3.2h-3.2" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
    "cadenas": '<rect x="3.2" y="7" width="9.6" height="7" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M5.4 7V5.2a2.6 2.6 0 0 1 5.2 0V7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    "cle": '<circle cx="5" cy="10.5" r="2.6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m7 8.8 6.4-6.4M11 4.8l2 2M9 6.8l1.6 1.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    "diplome": '<path d="m8 2.2 6 2.8-6 2.8-6-2.8zM3.5 6.4v3.4c0 1.4 2 2.6 4.5 2.6s4.5-1.2 4.5-2.6V6.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
}


def icone(nom: str, classe: str = "ico") -> str:
    return (
        f'<svg class="{classe}" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" '
        f'focusable="false">{ICONES[nom]}</svg>'
    )


def badge_niveau(texte: str) -> str:
    return f'<span class="badge badge--niveau">{e(texte)}</span>'


def badge_matiere(code: str, libelle: str) -> str:
    couleur = {"Ma": "ma", "Sc": "sc", "Trans": "trans"}.get(code, "ma")
    return f'<span class="badge badge--matiere badge--{couleur}">{e(libelle)}</span>'


def badge_type(livrable: dict) -> str:
    variante = "eval" if livrable["code"] == "Eval" else "sim"
    return f'<span class="badge badge--type badge--type-{variante}">{e(livrable["libelle"])}</span>'


def etoile_favori(label: str = "Sélection de l'enseignant") -> str:
    return (
        f'<span class="etoile" role="img" aria-label="{e(label)}" title="{e(label)}">'
        f'<span aria-hidden="true">★</span></span>'
    )


def html_repli(rec: dict) -> str:
    """Visuel de repli soigné quand la vignette est absente (et pendant son chargement)."""
    matiere = rec["matiere"]
    motif = rec["_motif"]
    if matiere == "Sc":
        courbes = ""
        flacon = (
            '<svg class="repli__flacon" viewBox="0 0 200 200" aria-hidden="true" focusable="false">'
            '<path d="M84 18h32M90 18v50L43 160a14 14 0 0 0 12 21h90a14 14 0 0 0 12-21L100 68V18" '
            'fill="none" stroke="#ffffff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>'
            '<path d="M57 126 47 152a11 11 0 0 0 9 16h88a11 11 0 0 0 9-16l-10-26c-20 9-42 9-62 4-8-2-16-2-24-4z" fill="#ff5a36"/>'
            '<circle cx="76" cy="100" r="6" fill="#ffffff" opacity=".65"/>'
            '<circle cx="120" cy="84" r="4" fill="#ffffff" opacity=".55"/>'
            '<circle cx="132" cy="100" r="2.6" fill="#ffffff" opacity=".5"/>'
            '</svg>'
        )
        return (
            f'<div class="repli repli--sc repli--m{motif}" aria-hidden="true">'
            f'<span class="repli__matiere">{e(rec["_matiere"]["etiquette"])}</span>{flacon}'
            f'<span class="repli__formule">pH · H₂O</span></div>'
        )
    if motif == 0:
        trace = (
            '<path d="M56 170C104 164 132 126 176 96s84-44 118-52" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round"/>'
            '<circle cx="98" cy="154" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="176" cy="96" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="256" cy="56" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
        )
    elif motif == 1:
        trace = (
            '<path d="M56 54C104 58 130 114 176 138s84 30 118 32" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round"/>'
            '<circle cx="100" cy="64" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="176" cy="138" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="250" cy="162" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
        )
    else:
        trace = (
            '<path d="M56 118C90 48 128 48 162 120s72 74 106 4 46-62 66-58" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round"/>'
            '<circle cx="100" cy="74" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="188" cy="146" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
            '<circle cx="274" cy="72" r="6" fill="#ff5a36" stroke="#ffffff" stroke-width="2"/>'
        )
    return (
        '<div class="repli repli--ma" aria-hidden="true">'
        f'<span class="repli__matiere">{e(rec["_matiere"]["etiquette"])}</span>'
        '<span class="repli__glyphe">∑</span>'
        '<svg class="repli__trace" viewBox="0 0 360 225" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
        '<g fill="none" stroke="#ffffff" stroke-opacity=".5" stroke-width="2.4" stroke-linecap="round">'
        '<path d="M44 178H312M66 196V40"/></g>'
        f'{trace}'
        '<text x="288" y="170" fill="#ffffff" fill-opacity=".72" font-family="Fira Sans, Arial, sans-serif" font-style="italic" font-size="17">f(x)</text>'
        '</svg>'
        '<span class="repli__formule">x ↦ f(x)</span>'
        '</div>'
    )


def html_media(rec: dict, prefixe: str, *, lazy: bool = True) -> str:
    repli = html_repli(rec)
    img = ""
    if rec.get("vignette"):
        chargement = ' loading="lazy"' if lazy else ""
        img = (
            f'<img class="carte__vignette" src="{e(prefixe + rec["vignette"])}" alt="" width="720" height="450"'
            f'{chargement} decoding="async">'
        )
    etoile = etoile_favori() if rec["favori"] else ""
    return f'<div class="carte__media">{repli}{img}{etoile}</div>'


def html_carte_activite(rec: dict, prefixe: str) -> str:
    """Carte complète d'activité (page Activités)."""
    tags = list(rec["tags"])
    visibles = tags[:4]
    chips = "".join(f'<li class="tag">{e(t)}</li>' for t in visibles)
    if len(tags) > 4:
        chips += f'<li class="tag tag--plus" title="{e(", ".join(tags[4:]))}">+{len(tags) - 4}</li>'
    data = (
        f'data-id="{e(rec["id"])}" data-niveau="{e(rec["niveau"])}" data-matiere="{e(rec["matiere"])}" '
        f'data-livrable="{e(rec["livrable"])}" data-favori="{"true" if rec["favori"] else "false"}" '
        f'data-search="{e(rec["_recherche"])}"'
    )
    libelle_ouvrir = "Ouvrir l'évaluation" if rec["livrable"] == "Eval" else "Ouvrir la simulation"
    return f'''<article class="carte carte--{e(rec["_matiere"]["code"].lower())}" id="activite-{e(rec["id"])}" {data}>
  {html_media(rec, prefixe)}
  <div class="carte__corps">
    <p class="badges">{badge_niveau(rec["_niveau"]["court"])}{badge_matiere(rec["matiere"], rec["matiere_libelle"])}{badge_type(rec["_livrable"])}</p>
    <p class="carte__theme"><span class="carte__puce" aria-hidden="true"></span>{e(rec["theme"])}</p>
    <h3 class="carte__titre">{e(rec["titre"])}</h3>
    <p class="carte__description">{e(rec["description"])}</p>
    <ul class="tags" aria-label="Mots-clés">{chips}</ul>
    <p class="carte__meta"><span>{e(rec["_poids"])}</span><span aria-hidden="true">·</span><span>Mis à jour le <time datetime="{e(rec["mtime"])}">{e(rec["_date_courte"])}</time></span></p>
    <div class="carte__actions">
      <a class="btn btn--principal btn--petit carte__lien" href="{e(prefixe + rec["href"])}" target="_blank" rel="noopener">{libelle_ouvrir}<span class="sr-only"> : {e(rec["titre"])} (nouvel onglet)</span>{icone("externe")}</a>
      <a class="btn btn--secondaire btn--petit carte__dl" href="{e(prefixe + rec["href"])}" download="{e(rec["fichier_public"])}">Télécharger<span class="sr-only"> : {e(rec["titre"])} (fichier HTML, {e(rec["_poids"])})</span>{icone("telecharger")}</a>
    </div>
  </div>
</article>'''


def html_activite_compacte(rec: dict, prefixe: str) -> str:
    """Carte compacte d'activité (pages chapitres)."""
    return f'''<article class="activite" data-favori="{"true" if rec["favori"] else "false"}">
  {html_media(rec, prefixe)}
  <div class="activite__corps">
    <p class="badges">{badge_type(rec["_livrable"])}{badge_matiere(rec["matiere"], rec["matiere_libelle"])}</p>
    <h4 class="activite__titre">{e(rec["titre"])}</h4>
    <p class="activite__description">{e(rec["description"])}</p>
    <div class="activite__actions">
      <a class="btn btn--principal btn--petit activite__lien" href="{e(prefixe + rec["href"])}" target="_blank" rel="noopener">Ouvrir<span class="sr-only"> : {e(rec["titre"])} (nouvel onglet)</span>{icone("externe")}</a>
      <a class="btn btn--secondaire btn--petit activite__dl" href="{e(prefixe + rec["href"])}" download="{e(rec["fichier_public"])}">Télécharger<span class="sr-only"> : {e(rec["titre"])} (fichier HTML, {e(rec["_poids"])})</span>{icone("telecharger")}</a>
    </div>
  </div>
</article>'''


def html_carte_diagnostic(d: dict, prefixe: str, *, variante: str = "home",
                          contexte_classe: str | None = None,
                          contexte_chapitre: str | None = None) -> str:
    """Carte de diagnostic : accueil (home), prérequis de chapitre (prerequis)."""
    couleur = d["_couleur"]
    href = prefixe + d["_href"]
    params = []
    if contexte_classe:
        params.append("classe=" + contexte_classe)
    if contexte_chapitre:
        params.append("chapitre=" + contexte_chapitre)
    if params:
        href += "?" + "&".join(params)
    classes = " ".join(f'<span class="puce-classe">{e(c["court"])}</span>' for c in d["_classes_libelles"])
    if variante == "home":
        comps = "".join(f'<li>{e(c["libelle"])}</li>' for c in d["_competences"])
        return f'''<article class="diag-carte diag-carte--{couleur}" data-id="{e(d["id"])}">
  <div class="diag-carte__haut">
    <span class="badge badge--pilote">Diagnostic pilote</span>{badge_matiere(d["matiere"], d["_matiere_libelle"])}
  </div>
  <p class="diag-carte__surtitre">Diagnostic {d["_numero"]:02d} · {e(d["matiere"])}</p>
  <h3 class="diag-carte__titre">{e(d["titre"])}</h3>
  <p class="diag-carte__sous">{e(d["sous_titre"])}</p>
  <p class="diag-carte__description">{e(d["description"])}</p>
  <p class="diag-carte__etiquette">Ce que vérifie ce diagnostic</p>
  <ul class="diag-carte__competences">{comps}</ul>
  <p class="diag-carte__meta">
    <span>{icone("horloge")} {e(str(d["duree_min"]).replace(".", ","))} min</span>
    <span>{d["_nb_questions"]} questions</span>
  </p>
  <p class="diag-carte__classes"><span class="diag-carte__classes-label">Conseillé en</span> {classes}</p>
  <p class="diag-carte__actions"><a class="btn btn--principal" href="{e(href)}">Faire le test<span class="sr-only"> : {e(d["titre"])}</span>{icone("fleche")}</a></p>
</article>'''
    comps = "".join(f'<li>{e(c["libelle"])}</li>' for c in d["_competences"][:4])
    return f'''<article class="prereq-carte diag-carte--{couleur}" data-id="{e(d["id"])}">
  <div class="prereq-carte__haut">
    <span class="badge badge--pilote">Diagnostic</span>{badge_matiere(d["matiere"], d["_matiere_libelle"])}
    <span class="prereq-carte__duree">{icone("horloge")} {e(str(d["duree_min"]).replace(".", ","))} min</span>
  </div>
  <h3 class="prereq-carte__titre">{e(d["titre"])}</h3>
  <p class="prereq-carte__sous">{e(d["sous_titre"])}</p>
  <p class="prereq-carte__description">{e(d["description"])}</p>
  <p class="prereq-carte__etiquette">Compétences vérifiées</p>
  <ul class="prereq-carte__competences">{comps}</ul>
  <p class="prereq-carte__actions">
    <a class="btn btn--secondaire btn--petit" href="{e(href)}">Faire le diagnostic<span class="sr-only"> : {e(d["titre"])}</span>{icone("fleche")}</a>
  </p>
</article>'''


# ---------------------------------------------------------------------------
# Coquille commune (head, en-tête, pied de page)
# ---------------------------------------------------------------------------

def entete_html(ctx: dict, page: str, prefixe: str) -> str:
    site = ctx["site"]
    if page == "accueil":
        href_parcours, href_diags = "#parcours", "#diagnostics"
    else:
        href_parcours = prefixe + "index.html#parcours"
        href_diags = prefixe + "index.html#diagnostics"
    section = {"accueil": "parcours", "chapitre": "parcours", "activites": "activites",
               "avenir": "avenir", "diagnostic": "diagnostics", "ressources": "ressources",
               "enseignant": "enseignant"}.get(page, "")
    items = [
        ("parcours", href_parcours, "Parcours", False),
        ("activites", prefixe + "activites.html", "Activités", False),
        ("avenir", prefixe + "simulations-a-venir.html", "À venir", False),
        ("diagnostics", href_diags, "Diagnostics", False),
        ("ressources", prefixe + "ressources.html", ctx.get("nav_ressources") or "Ressources générales", False),
        ("enseignant", prefixe + "enseignant/index.html", "Espace enseignant", False),
        ("github", site["depot"], "GitHub", True),
    ]
    liens = []
    for cle, href, libelle, externe in items:
        classes = ["nav__lien"]
        aria = ""
        if cle == section:
            classes.append("nav__lien--actif")
            if page in ("accueil",):
                pass
            elif cle == page:
                aria = ' aria-current="page"'
            else:
                aria = ' aria-current="true"'
        if externe:
            classes.append("nav__lien--github")
            liens.append(
                f'<a class="{" ".join(classes)}" href="{e(href)}" target="_blank" rel="noopener">{libelle}'
                f'<span class="sr-only"> (nouvel onglet)</span>{icone("externe")}</a>'
            )
        else:
            liens.append(f'<a class="{" ".join(classes)}" href="{e(href)}"{aria}>{libelle}</a>')
    logo = f'{prefixe}assets/marque.svg'
    return f'''<header class="entete" id="haut">
  <div class="entete__filet" aria-hidden="true"></div>
  <div class="conteneur entete__interieur">
    <a class="marque" href="{e(prefixe + "index.html")}">
      <img class="marque__logo" src="{e(logo)}" alt="" width="46" height="46">
      <span class="marque__texte">
        <span class="marque__nom">{e(ctx["marque_nom"])}</span>
        <span class="marque__sous">{mots_couleur(ctx["marque_sous"])}</span>
      </span>
    </a>
    <nav class="nav" aria-label="Navigation principale">
      {"".join(liens)}
    </nav>
  </div>
</header>'''


def pied_html(ctx: dict, prefixe: str) -> str:
    site = ctx["site"]
    return f'''<footer class="pied" aria-label="Pied de page">
  <div class="conteneur pied__grille">
    <div class="pied__marque">
      <a class="marque marque--pied" href="{e(prefixe + "index.html")}">
        <img class="marque__logo" src="{e(prefixe + "assets/marque.svg")}" alt="" width="46" height="46">
        <span class="marque__texte">
          <span class="marque__nom">{e(ctx["marque_nom"])}</span>
          <span class="marque__sous">{mots_couleur(ctx["marque_sous"])}</span>
        </span>
      </a>
      <p class="pied__accroche">{e(site["slogan"])}</p>
      <p class="pied__etab">{e(site["etablissement"])} · {e(site["baseline"])}</p>
    </div>
    <nav class="pied__col" aria-label="Explorer le site">
      <p class="pied__titre">Explorer</p>
      <ul class="pied__liens">
        <li><a href="{e(prefixe + "index.html#parcours")}">Parcours par classe</a></li>
        <li><a href="{e(prefixe + "activites.html")}">Toutes les activités</a></li>
        <li><a href="{e(prefixe + "simulations-a-venir.html")}">Simulations à venir</a></li>
        <li><a href="{e(prefixe + "index.html#diagnostics")}">Diagnostics de prérequis</a></li>
        <li><a href="{e(prefixe + "ressources.html")}">{e(ctx.get("nav_ressources") or "Ressources générales")}</a></li>
        <li><a href="{e(prefixe + "enseignant/index.html")}">Espace enseignant</a></li>
        <li><a href="{e(prefixe + "index.html#comment")}">Comment ça marche</a></li>
      </ul>
    </nav>
    <div class="pied__col">
      <p class="pied__titre">Informations</p>
      <ul class="pied__liens">
        <li>Crédit : <strong>{e(site["credit"])}</strong></li>
        <li>Licence : <a href="{e(site["licence_url"])}" target="_blank" rel="noopener">{e(site["licence"])}<span class="sr-only"> (nouvel onglet)</span></a></li>
        <li>Dépôt : <a href="{e(site["depot"])}" target="_blank" rel="noopener">GitHub<span class="sr-only"> (nouvel onglet)</span></a></li>
        <li>Mise à jour : <time datetime="{e(ctx["date_iso"])}">{e(ctx["date_fr"])}</time></li>
        <li>Année scolaire : {e(ctx["annee"])}</li>
      </ul>
    </div>
  </div>
  <div class="conteneur pied__bas">
    <p>Outil pédagogique — aucune donnée envoyée à un serveur. Aucun cookie de mesure, aucun traceur.</p>
    <a class="pied__haut" href="#haut">Retour en haut <span aria-hidden="true">↑</span></a>
  </div>
</footer>'''


def coquille(ctx: dict, chemin: str, *, page: str, titre_page: str, description: str,
             contenu: str, jsonld=None, scripts: list[str] | None = None,
             css: list[str] | None = None, og_type: str = "website",
             og_image_alt: str = "") -> str:
    site = ctx["site"]
    prefixe = prefixe_pour(chemin)
    canonique = ctx["url_base"] if chemin == "index.html" else url_absolue(ctx, chemin)
    description = tronquer(description, 175)
    scripts = scripts or []
    css = css or []
    tete = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(titre_page)}</title>",
        f'<meta name="description" content="{e(description)}">',
        f'<meta name="author" content="{e(site["credit"])}">',
        '<meta name="color-scheme" content="light">',
        '<meta name="theme-color" content="#ffffff">',
        f'<link rel="canonical" href="{e(canonique)}">',
        f'<meta property="og:type" content="{e(og_type)}">',
        '<meta property="og:locale" content="fr_FR">',
        f'<meta property="og:site_name" content="{e(site["nom"])}">',
        f'<meta property="og:title" content="{e(titre_page)}">',
        f'<meta property="og:description" content="{e(description)}">',
        f'<meta property="og:url" content="{e(canonique)}">',
    ]
    if ctx["og_image"]:
        alt = og_image_alt or f"{site['nom']} — {site['baseline']}"
        tete += [
            f'<meta property="og:image" content="{e(ctx["url_base"] + "assets/og-image.png")}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{e(alt)}">',
        ]
    tete += [
        f'<meta name="twitter:card" content="{"summary_large_image" if ctx["og_image"] else "summary"}">',
        f'<meta name="twitter:title" content="{e(titre_page)}">',
        f'<meta name="twitter:description" content="{e(description)}">',
    ]
    if ctx["og_image"]:
        tete.append(f'<meta name="twitter:image" content="{e(ctx["url_base"] + "assets/og-image.png")}">')
    tete += [
        f'<link rel="icon" href="{e(prefixe)}assets/favicon.svg" type="image/svg+xml">',
    ]
    if ctx["favicon_ico"]:
        tete.append(f'<link rel="icon" href="{e(prefixe)}favicon.ico" sizes="32x32">')
    tete.append(f'<link rel="stylesheet" href="{e(prefixe)}assets/portail.css">')
    for feuille in css:
        tete.append(f'<link rel="stylesheet" href="{e(prefixe + feuille)}">')
    tete.append('<script>document.documentElement.classList.remove("no-js");document.documentElement.classList.add("js");</script>')
    if jsonld is not None:
        tete.append(f'<script type="application/ld+json">{json_pour_script(jsonld)}</script>')

    scripts_html = [f'<script src="{e(prefixe)}assets/portail.js" defer></script>']
    for s in scripts:
        scripts_html.append(f'<script src="{e(prefixe + s)}" defer></script>')

    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr" class="no-js">\n'
        "<head>\n"
        + "\n".join("  " + ligne for ligne in tete)
        + "\n</head>\n"
        f'<body class="page-{e(page)}" data-page="{e(page)}">\n'
        '<a class="saut" href="#contenu">Aller au contenu</a>\n'
        + entete_html(ctx, page, prefixe) + "\n"
        + '<main id="contenu" tabindex="-1">\n' + contenu + "\n</main>\n"
        + pied_html(ctx, prefixe) + "\n"
        + "\n".join(scripts_html) + "\n"
        "</body>\n</html>\n"
    )



# ---------------------------------------------------------------------------
# Accueil
# ---------------------------------------------------------------------------

TITRES_COURTS_DIAG = {
    "diag-algebre": "Passage à l'algèbre",
    "diag-x10": "Automatismes ×10 / ÷10",
    "diag-unites": "Grandeurs et unités",
}


def titre_court_diag(d: dict) -> str:
    if d["id"] in TITRES_COURTS_DIAG:
        return TITRES_COURTS_DIAG[d["id"]]
    if "—" in d["titre"]:
        return d["titre"].split("—", 1)[1].strip()
    return d["titre"]


def hero_deco_html(ctx: dict, nb_chapitres: int) -> str:
    return f'''<div class="hero__deco" aria-hidden="true">
  <div class="deco__scene">
    <div class="deco__feuille deco__feuille--arriere">
      <div class="deco__arriere-haut"><span class="deco__tag">Sciences</span><span class="deco__arriere-code">Fiche mémo</span></div>
      <p class="deco__arriere-titre">Chimie — pH</p>
      <p class="deco__arriere-formule">pH = −log[H₃O⁺]</p>
      <span class="deco__bulle deco__bulle--1"></span>
      <span class="deco__bulle deco__bulle--2"></span>
      <span class="deco__bulle deco__bulle--3"></span>
    </div>
    <div class="deco__feuille deco__feuille--avant">
      <span class="deco__scotch"></span>
      <div class="deco__bandeau"><span>2nde BP · Maths</span><span>Fiche de parcours</span></div>
      <svg class="deco__graphe" viewBox="0 0 320 130" focusable="false">
        <defs>
          <pattern id="deco-grille" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M20 0H0V20" fill="none" stroke="#1f4bff" stroke-opacity=".15" stroke-width="1"/>
          </pattern>
        </defs>
        <rect x="10" y="8" width="300" height="114" rx="4" fill="#f1f1f1"/>
        <rect x="10" y="8" width="300" height="114" rx="4" fill="url(#deco-grille)"/>
        <g fill="none" stroke="#111111" stroke-width="2" stroke-linecap="round">
          <path d="M42 110H302M42 110V20"/>
        </g>
        <path d="M50 46C104 54 132 86 172 94s82 8 122 10" fill="none" stroke="#1f4bff" stroke-width="3.6" stroke-linecap="round"/>
        <g fill="#ff5a36" stroke="#111111" stroke-width="1.6">
          <circle cx="86" cy="56" r="5"/><circle cx="172" cy="94" r="5"/><circle cx="252" cy="101" r="5"/>
        </g>
        <text x="266" y="30" fill="#111111" font-family="Fira Sans, Arial, sans-serif" font-style="italic" font-size="15">f(x)</text>
        <text x="288" y="124" fill="#111111" font-family="Fira Sans, Arial, sans-serif" font-style="italic" font-size="14">x</text>
      </svg>
      <p class="deco__fiche-theme">Fonctions</p>
      <p class="deco__fiche-titre">D'une situation<br>à une courbe</p>
      <ol class="deco__etapes">
        <li><span class="deco__puce">1</span><span>Lecture graphique</span><span class="deco__check">✓</span></li>
        <li><span class="deco__puce">2</span><span>Aspect algébrique</span><span class="deco__check deco__check--vide"></span></li>
      </ol>
      <span class="deco__etoile">★</span>
    </div>
    <div class="deco__pastille"><strong>{nb_chapitres}</strong><span>chapitres</span></div>
    <p class="deco__note">on avance<br>à son rythme !</p>
  </div>
</div>'''


def html_carte_classe(classe: dict, chapitres: list[dict]) -> str:
    siens = [c for c in chapitres if c["classe"] == classe["code"]]
    n = len(siens)
    return f'''<button type="button" class="classe-carte" data-classe="{e(classe["code"])}" aria-pressed="false">
  <span class="classe-carte__haut"><span class="classe-carte__code">{e(classe["code"])}</span><span class="classe-carte__coche" aria-hidden="true">✓</span></span>
  <span class="classe-carte__nom">{e(classe["libelle"])}</span>
  <span class="classe-carte__accroche">{e(classe.get("accroche", ""))}</span>
  <span class="classe-carte__pied">{n} {pluriel(n, "chapitre")}</span>
</button>'''


def html_carte_chapitre(ch: dict, prefixe: str) -> str:
    prereq = ""
    if ch["prerequis"]:
        chips = "".join(
            f'<a class="prereq-chip" href="{e(prefixe + d["_href"])}?classe={e(ch["classe"])}&amp;chapitre={e(ch["id"])}">{e(titre_court_diag(d))}</a>'
            for d in ch["prerequis"]
        )
        prereq = (
            '<p class="chapitre-carte__prereq"><span class="chapitre-carte__prereq-label">'
            f'{icone("diplome")} Prérequis</span><span class="chapitre-carte__prereq-chips">{chips}</span></p>'
        )
    etoile = etoile_favori("Chapitre avec une sélection de l'enseignant") if ch["contient_favori"] else ""
    n_niveaux = len(ch["niveaux"])
    n_act = len(ch["activites"])
    return f'''<article class="chapitre-carte" data-id="{e(ch["id"])}" data-classe="{e(ch["classe"])}" data-matiere="{e(ch["matiere"])}" data-search="{e(ch["_recherche"])}">
  <div class="chapitre-carte__haut">
    <p class="chapitre-carte__folio"><span class="chapitre-carte__folio-num">{ch["_numero_classe"]:02d}</span><span class="chapitre-carte__folio-label">chapitre</span></p>
    <p class="badges">{badge_niveau(ch["classe_court"])}{badge_matiere(ch["matiere"], ch["matiere_libelle"])}</p>
    {etoile}
  </div>
  <h4 class="chapitre-carte__titre">{e(ch["titre"])}</h4>
  <p class="chapitre-carte__resume">{e(ch["resume"])}</p>
  {prereq}
  <p class="chapitre-carte__meta">
    <span>{n_niveaux} {pluriel(n_niveaux, "niveau", "niveaux")}</span>
    <span aria-hidden="true">·</span>
    <span>{n_act} {pluriel(n_act, "activité")}</span>
  </p>
  <p class="chapitre-carte__actions">
    <a class="chapitre-carte__lien" href="{e(prefixe + ch["href"])}">Voir le parcours<span class="sr-only"> : {e(ch["titre"])}</span>{icone("fleche")}</a>
  </p>
</article>'''


def construire_accueil(ctx: dict, donnees: dict) -> str:
    site = ctx["site"]
    classes: list[dict] = donnees["classes"]
    matieres: list[dict] = donnees["matieres"]
    chapitres: list[dict] = donnees["chapitres"]
    diagnostics: list[dict] = donnees["diagnostics"]
    sims: list[dict] = donnees["sims"]
    nb_classes = len(classes)
    nb_chapitres = len(chapitres)
    nb_sims = len(sims)
    nb_diags = len(diagnostics)

    # --- Hero
    hero = f'''<section class="hero" aria-labelledby="titre-hero">
  <div class="conteneur hero__grille">
    <div class="hero__texte">
      <p class="hero__surtitre"><span class="hero__etab">{e(site["etablissement"])}</span><span class="hero__baseline">{e(site["baseline"])}</span></p>
      <div class="hero__titre-enveloppe">
        <h1 class="hero__titre" id="titre-hero">
          <span class="hero__ligne1">{e(ctx["marque_nom"])}</span>
          <span class="hero__ligne2">{mots_couleur(ctx["marque_sous"])}</span>
        </h1>
        <span class="hero__annotation" aria-hidden="true">à votre rythme !</span>
      </div>
      <p class="hero__slogan">{e(site["slogan"])}</p>
      <p class="hero__intro">{e(site["intro"])}</p>
      <div class="hero__actions">
        <a class="btn btn--principal btn--grand" href="#parcours">Choisir ma classe{icone("fleche")}</a>
        <a class="btn btn--secondaire btn--grand" href="#diagnostics">Voir les diagnostics</a>
      </div>
      <dl class="chiffres">
        <div class="chiffre"><dt>classes</dt><dd>{nb_classes}</dd></div>
        <div class="chiffre"><dt>chapitres</dt><dd>{nb_chapitres}</dd></div>
        <div class="chiffre"><dt>simulations</dt><dd>{nb_sims}</dd></div>
        <div class="chiffre"><dt>diagnostics</dt><dd>{nb_diags}</dd></div>
      </dl>
    </div>
    {hero_deco_html(ctx, nb_chapitres)}
  </div>
</section>'''

    # --- Parcours
    classes_html = "".join(html_carte_classe(c, chapitres) for c in classes)
    compte_matieres = {m["code"]: sum(1 for ch in chapitres if ch["matiere"] == m["code"]) for m in matieres}
    matieres_boutons = [
        f'<button type="button" class="filtre" data-filtre="matiere" data-valeur="" aria-pressed="true">Toutes <span class="filtre__compte" aria-hidden="true">{nb_chapitres}</span></button>'
    ]
    for m in matieres:
        matieres_boutons.append(
            f'<button type="button" class="filtre filtre--{e(m["code"].lower())}" data-filtre="matiere" data-valeur="{e(m["code"])}" aria-pressed="false">'
            f'<span class="filtre__puce" aria-hidden="true"></span>{e(m["libelle"])} <span class="filtre__compte" aria-hidden="true">{compte_matieres[m["code"]]}</span></button>'
        )

    blocs_classes = []
    for i_classe, classe in enumerate(classes):
        siens = [ch for ch in chapitres if ch["classe"] == classe["code"]]
        if not siens:
            continue
        matieres_classe = [m for m in matieres if any(ch["matiere"] == m["code"] for ch in siens)]
        double = len(matieres_classe) > 1
        groupes = []
        for m in matieres_classe:
            cartes = "".join(html_carte_chapitre(ch, "") for ch in siens if ch["matiere"] == m["code"])
            etiquette = ""
            if double:
                etiquette = (
                    f'<p class="groupe-matiere__etiquette groupe-matiere__etiquette--{e(m["code"].lower())}">'
                    f'<span class="groupe-matiere__puce" aria-hidden="true"></span>{e(m["etiquette"])}'
                    f'<span class="groupe-matiere__filet" aria-hidden="true"></span></p>'
                )
            groupes.append(
                f'<div class="groupe-matiere" data-matiere="{e(m["code"])}">{etiquette}<div class="grille grille--chapitres">{cartes}</div></div>'
            )
        n_classe = len(siens)
        blocs_classes.append(f'''<section class="classe-groupe" data-classe="{e(classe["code"])}" aria-labelledby="titre-classe-{e(classe["code"].lower())}">
  <header class="classe-groupe__entete">
    <div class="classe-groupe__titre-enveloppe">
      <span class="classe-groupe__index" aria-hidden="true">{i_classe + 1:02d}</span>
      <h3 class="classe-groupe__titre" id="titre-classe-{e(classe["code"].lower())}">{e(classe["libelle"])}</h3>
      <span class="classe-groupe__code" aria-hidden="true">{e(classe["code"])}</span>
    </div>
    <p class="classe-groupe__compte"><span class="compte-texte" data-total="{n_classe}">{n_classe} {pluriel(n_classe, "chapitre")}</span></p>
  </header>
  <p class="classe-groupe__accroche">{e(classe.get("accroche", ""))}</p>
  {"".join(groupes)}
</section>''')

    parcours = f'''<section class="parcours" id="parcours" aria-labelledby="titre-parcours">
  <div class="conteneur">
    <header class="section__entete">
      <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Le parcours</p>
      <h2 class="section__titre" id="titre-parcours">Choisissez votre classe,<br><em>puis votre matière.</em></h2>
      <p class="section__intro">Chaque chapitre réunit les diagnostics de prérequis utiles, des niveaux progressifs et les simulations à lancer en un clic.</p>
    </header>
    <div class="classes" id="selecteur-classes" role="group" aria-label="Filtrer les chapitres par classe">{classes_html}</div>
    <div class="parcours-outils">
      <div class="filtre-groupe" role="group" aria-labelledby="etiquette-matiere-accueil">
        <span class="filtre-groupe__etiquette" id="etiquette-matiere-accueil">Matière</span>
        <div class="filtre-groupe__boutons">{"".join(matieres_boutons)}</div>
      </div>
      <form class="recherche-chapitres" id="form-chapitres" role="search">
        <label class="sr-only" for="recherche-chapitres">Rechercher un chapitre</label>
        <div class="recherche-chapitres__boite">
          {icone("loupe")}
          <input type="search" id="recherche-chapitres" name="q" placeholder="Rechercher : fractions, pH, dérivation…" autocomplete="off" spellcheck="false">
          <button type="button" class="recherche__effacer" id="effacer-chapitres" aria-label="Effacer la recherche" title="Effacer la recherche" hidden>{icone("croix")}</button>
        </div>
      </form>
      <p class="compteur" role="status" aria-live="polite" aria-atomic="true"><strong id="compteur-chapitres">{nb_chapitres}</strong> <span id="compteur-chapitres-texte">{pluriel(nb_chapitres, "chapitre")}</span></p>
      <button type="button" class="lien-btn" id="reinitialiser-parcours">Réinitialiser</button>
    </div>
    <noscript><p class="note-noscript">La recherche et les filtres nécessitent JavaScript ; tous les chapitres sont affichés ci-dessous.</p></noscript>
    <div class="chapitres" id="liste-chapitres">{"".join(blocs_classes)}</div>
    <div class="vide" id="vide-parcours" hidden>
      <p class="vide__dessin" aria-hidden="true">?</p>
      <h3 class="vide__titre">Aucun chapitre ne correspond</h3>
      <p class="vide__texte">Essayez un autre mot-clé, ou élargissez la classe et la matière.</p>
      <p class="vide__requete" id="vide-parcours-requete"></p>
      <button type="button" class="btn btn--principal" id="reinitialiser-parcours-vide">Réinitialiser les filtres</button>
    </div>
  </div>
</section>'''

    # --- Diagnostics
    diags_html = "".join(html_carte_diagnostic(d, "", variante="home") for d in diagnostics)
    diagnostics_section = f'''<section class="diagnostics bande" id="diagnostics" aria-labelledby="titre-diagnostics">
  <div class="conteneur">
    <header class="section__entete section__entete--rangee">
      <div>
        <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Diagnostics</p>
        <h2 class="section__titre" id="titre-diagnostics">Trois diagnostics pour situer<br><em>les prérequis.</em></h2>
        <p class="section__intro">Avant d'entrer dans un chapitre, vérifiez les notions indispensables. Le bilan par compétence oriente vers les activités utiles — sans note, sans compte.</p>
      </div>
      <p class="section__mention"><span class="badge badge--pilote">Diagnostics pilotes</span> Outils de positionnement, à valider en classe.</p>
    </header>
    <div class="grille grille--diags">{diags_html}</div>
  </div>
</section>'''

    # --- Comment ça marche
    guide = f'''<section class="guide" id="comment" aria-labelledby="titre-guide">
  <div class="conteneur">
    <header class="section__entete">
      <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Mode d'emploi</p>
      <h2 class="section__titre" id="titre-guide">Comment ça marche ?</h2>
      <p class="section__intro">Trois temps, que l'on soit élève ou enseignant.</p>
    </header>
    <ol class="guide__etapes">
      <li class="guide__etape">
        <span class="guide__num" aria-hidden="true">1</span>
        <h3 class="guide__etape-titre">Tester les prérequis</h3>
        <p>Choisissez un chapitre : les diagnostics associés vérifient les notions utiles en 10 à 15 minutes, une question à la fois.</p>
        <a class="lien-fleche" href="#diagnostics">Voir les diagnostics{icone("fleche")}</a>
      </li>
      <li class="guide__etape">
        <span class="guide__num" aria-hidden="true">2</span>
        <h3 class="guide__etape-titre">Suivre les niveaux</h3>
        <p>Chaque chapitre propose des niveaux ordonnés. Les simulations s'ouvrent dans un nouvel onglet, à projeter ou à manipuler à son rythme.</p>
        <a class="lien-fleche" href="activites.html">Parcourir les activités{icone("fleche")}</a>
      </li>
      <li class="guide__etape">
        <span class="guide__num" aria-hidden="true">3</span>
        <h3 class="guide__etape-titre">Exporter son bilan</h3>
        <p>À la fin d'un diagnostic, téléchargez le bilan (.json) et sa clé (.txt), puis importez-les dans Analyse_Evaluations pour un suivi par compétence.</p>
        <a class="lien-fleche" href="enseignant/index.html">Espace enseignant{icone("fleche")}</a>
      </li>
    </ol>
    <aside class="guide__note" aria-label="Limites et données personnelles">
      <span class="guide__note-icone" aria-hidden="true">{icone("cadenas", "ico ico--grand")}</span>
      <div>
        <p class="guide__note-titre">Phase 1 : sans compte, sans serveur.</p>
        <p>La progression n'est pas enregistrée sur le site. Les réponses restent dans le navigateur et dans les fichiers que l'élève télécharge : aucune donnée n'est envoyée à un serveur. L'enseignant importe ensuite les copies dans l'application <a href="enseignant/index.html">Analyse_Evaluations</a> (espace enseignant).</p>
      </div>
    </aside>
  </div>
</section>'''

    rs = donnees.get("ressources")
    emplacements = donnees.get("emplacements")
    teaser_avenir = (construire_teaser_avenir(ctx, emplacements) + "\n") if emplacements else ""
    teaser = (construire_teaser_ressources(ctx, rs) + "\n") if rs else ""

    contenu = hero + "\n" + parcours + "\n" + diagnostics_section + "\n" + teaser_avenir + teaser + guide

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": site["nom"],
        "description": site["intro"],
        "url": ctx["url_base"],
        "inLanguage": "fr",
        "mainEntity": {
            "@type": "ItemList",
            "name": "Parcours par classe et par chapitre",
            "numberOfItems": len(chapitres),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": f"{ch['classe_court']} — {ch['titre']}",
                    "url": url_absolue(ctx, ch["href"]),
                }
                for i, ch in enumerate(chapitres)
            ],
        },
    }
    parts = []
    if emplacements:
        parts.append({
            "@type": "CollectionPage",
            "name": emplacements["titre"],
            "url": url_absolue(ctx, "simulations-a-venir.html"),
        })
    if rs:
        parts.append({
            "@type": "CollectionPage",
            "name": rs["page"]["titre"],
            "url": url_absolue(ctx, "ressources.html"),
        })
    if parts:
        jsonld["hasPart"] = parts
    titre_page = f"{site['nom']} · {site['baseline']}"
    description = (
        f"{site['slogan']} {nb_chapitres} chapitres, {nb_diags} diagnostics de prérequis et "
        f"{nb_sims} simulations interactives pour le CAP et le Bac Pro."
    )
    return coquille(ctx, "index.html", page="accueil", titre_page=titre_page,
                    description=description, contenu=contenu, jsonld=jsonld,
                    css=["assets/avenir.css"])



# ---------------------------------------------------------------------------
# Page Activités
# ---------------------------------------------------------------------------

def construire_activites(ctx: dict, donnees: dict) -> str:
    site = ctx["site"]
    sims: list[dict] = donnees["sims"]
    total = len(sims)
    favoris = sum(1 for s in sims if s["favori"])

    niveaux_presents = []
    for n in donnees["cat_niveaux"]:
        liste = [s for s in sims if s["niveau"] == n["code"]]
        if liste:
            niveaux_presents.append((n, liste))
    matieres_presentes = []
    for m in donnees["matieres"]:
        liste = [s for s in sims if s["matiere"] == m["code"]]
        if liste:
            matieres_presentes.append((m, liste))
    livrables_presents = []
    for lv in donnees["cat_livrables"]:
        liste = [s for s in sims if s["livrable"] == lv["code"]]
        if liste:
            livrables_presents.append((lv, liste))

    # --- Hero compact
    suggestions = [("fractions", "fractions"), ("probabilités", "probabilités"), ("pH", "pH")]
    sugg_html = "".join(
        f'<button type="button" class="suggestion" data-suggestion="{e(valeur)}" aria-label="Rechercher « {e(texte)} »">{e(texte)}</button>'
        for texte, valeur in suggestions
    )
    hero = f'''<section class="hero-activites" aria-labelledby="titre-activites">
  <div class="conteneur">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Catalogue</p>
    <h1 class="hero-activites__titre" id="titre-activites">Toutes les activités</h1>
    <p class="hero-activites__intro">{e(f"Les {total} simulations et évaluations du parcours, à lancer en un clic. Cherchez par mot-clé, ou filtrez par niveau, matière et type.")}</p>
    <form class="recherche-activites" id="form-recherche" role="search">
      <label class="sr-only" for="recherche">Rechercher une activité</label>
      <button type="submit" class="recherche-activites__loupe" aria-label="Rechercher">{icone("loupe", "ico ico--grand")}</button>
      <input type="search" id="recherche" name="q" placeholder="Rechercher : fractions, probabilités, pH…" autocomplete="off" spellcheck="false" aria-describedby="aide-recherche">
      <span class="recherche-activites__aide" id="aide-recherche"><kbd class="raccourci" id="raccourci-recherche" aria-hidden="true">/</kbd></span>
      <button type="button" class="recherche__effacer recherche-activites__effacer" id="effacer-recherche" aria-label="Effacer la recherche" title="Effacer la recherche" hidden>{icone("croix", "ico ico--grand")}</button>
    </form>
    <div class="suggestions"><span class="suggestions__label">Essayez :</span>{sugg_html}</div>
  </div>
</section>'''

    # --- Barre d'outils
    boutons_niveau = [
        f'<button type="button" class="filtre" data-filtre="niveau" data-valeur="" aria-pressed="true">Tous <span class="filtre__compte" aria-hidden="true">{total}</span></button>'
    ]
    for n, liste in niveaux_presents:
        boutons_niveau.append(
            f'<button type="button" class="filtre" data-filtre="niveau" data-valeur="{e(n["code"])}" aria-pressed="false" title="{e(n["libelle"])}">{e(n["code"])} <span class="filtre__compte" aria-hidden="true">{len(liste)}</span></button>'
        )
    boutons_matiere = [
        f'<button type="button" class="filtre" data-filtre="matiere" data-valeur="" aria-pressed="true">Toutes <span class="filtre__compte" aria-hidden="true">{total}</span></button>'
    ]
    for m, liste in matieres_presentes:
        boutons_matiere.append(
            f'<button type="button" class="filtre filtre--{e(m["code"].lower())}" data-filtre="matiere" data-valeur="{e(m["code"])}" aria-pressed="false"><span class="filtre__puce" aria-hidden="true"></span>{e(m["libelle"])} <span class="filtre__compte" aria-hidden="true">{len(liste)}</span></button>'
        )
    boutons_type = [
        f'<button type="button" class="filtre" data-filtre="type" data-valeur="" aria-pressed="true">Tous <span class="filtre__compte" aria-hidden="true">{total}</span></button>'
    ]
    for lv, liste in livrables_presents:
        boutons_type.append(
            f'<button type="button" class="filtre" data-filtre="type" data-valeur="{e(lv["code"])}" aria-pressed="false">{e(lv["pluriel"])} <span class="filtre__compte" aria-hidden="true">{len(liste)}</span></button>'
        )
    nb_mot = total
    compteur_texte = f"{pluriel(nb_mot, 'activité')} affichée{'' if nb_mot <= 1 else 's'}"
    outils = f'''<div class="outils" id="outils" aria-label="Recherche et filtres">
  <div class="outils__ligne">
    <div class="filtre-groupe" role="group" aria-labelledby="etiquette-niveau">
      <span class="filtre-groupe__etiquette" id="etiquette-niveau">Niveau</span>
      <div class="filtre-groupe__boutons">{"".join(boutons_niveau)}</div>
    </div>
    <div class="filtre-groupe" role="group" aria-labelledby="etiquette-matiere">
      <span class="filtre-groupe__etiquette" id="etiquette-matiere">Matière</span>
      <div class="filtre-groupe__boutons">{"".join(boutons_matiere)}</div>
    </div>
    <div class="filtre-groupe" role="group" aria-labelledby="etiquette-type">
      <span class="filtre-groupe__etiquette" id="etiquette-type">Type</span>
      <div class="filtre-groupe__boutons">{"".join(boutons_type)}</div>
    </div>
  </div>
  <div class="outils__pied">
    <div class="filtre-groupe filtre-groupe--selection" role="group" aria-label="Sélection de l'enseignant">
      <button type="button" class="filtre filtre--selection" data-filtre="selection" data-valeur="1" aria-pressed="false"><span class="filtre__etoile" aria-hidden="true">★</span> Sélection <span class="filtre__compte" aria-hidden="true">{favoris}</span></button>
    </div>
    <p class="compteur" role="status" aria-live="polite" aria-atomic="true"><strong id="compteur-nb">{total}</strong> <span id="compteur-texte">{compteur_texte}</span></p>
    <button type="button" class="lien-btn" id="reinitialiser">Réinitialiser</button>
  </div>
</div>'''

    # --- Catalogue groupé niveau > matière
    blocs = []
    for i_niveau, (n, liste) in enumerate(niveaux_presents):
        matieres_du_niveau = [m for m in donnees["matieres"] if any(s["matiere"] == m["code"] for s in liste)]
        double = len(matieres_du_niveau) > 1
        groupes = []
        for m in matieres_du_niveau:
            cartes = "".join(html_carte_activite(s, "") for s in liste if s["matiere"] == m["code"])
            etiquette = ""
            if double:
                etiquette = (
                    f'<p class="groupe-matiere__etiquette groupe-matiere__etiquette--{e(m["code"].lower())}">'
                    f'<span class="groupe-matiere__puce" aria-hidden="true"></span>{e(m["etiquette"])}'
                    f'<span class="groupe-matiere__filet" aria-hidden="true"></span></p>'
                )
            groupes.append(f'<div class="groupe-matiere" data-matiere="{e(m["code"])}">{etiquette}<div class="grille grille--activites">{cartes}</div></div>')
        blocs.append(f'''<section class="niveau" id="niveau-{e(n["code"].lower())}" data-niveau="{e(n["code"])}" aria-labelledby="titre-niveau-{e(n["code"].lower())}">
  <header class="niveau__entete">
    <span class="niveau__index" aria-hidden="true">{i_niveau + 1:02d}</span>
    <h2 class="niveau__titre" id="titre-niveau-{e(n["code"].lower())}">{e(n["libelle"])}</h2>
    <p class="niveau__compte"><span class="compte-texte" data-total="{len(liste)}">{len(liste)} {pluriel(len(liste), "activité")}</span></p>
  </header>
  {"".join(groupes)}
</section>''')

    catalogue = f'''<section class="catalogue" id="catalogue" aria-label="Catalogue des activités">
  <div class="conteneur">
    {outils}
    <noscript><p class="note-noscript">La recherche et les filtres nécessitent JavaScript ; les {total} activités sont toutes affichées ci-dessous.</p></noscript>
    <div class="catalogue__liste">{"".join(blocs)}</div>
    <div class="vide" id="vide" hidden>
      <p class="vide__dessin" aria-hidden="true">?</p>
      <h2 class="vide__titre">Aucune activité ne correspond</h2>
      <p class="vide__texte">Essayez un autre mot-clé, ou élargissez vos filtres.</p>
      <p class="vide__requete" id="vide-requete"></p>
      <button type="button" class="btn btn--principal" id="reinitialiser-vide">Réinitialiser les filtres</button>
    </div>
  </div>
</section>'''

    contenu = hero + "\n" + catalogue
    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Toutes les activités",
        "description": site["intro"],
        "url": url_absolue(ctx, "activites.html"),
        "inLanguage": "fr",
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": total,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": s["titre"],
                    "url": url_absolue(ctx, s["href"]),
                }
                for i, s in enumerate(sims)
            ],
        },
    }
    titre_page = f"Toutes les activités · {site['nom']}"
    description = (
        f"Les {total} simulations et évaluations interactives de maths et de sciences (CAP, Bac Pro) : "
        "recherche, filtres par niveau, matière et type, ouverture en ligne ou téléchargement."
    )
    return coquille(ctx, "activites.html", page="activites", titre_page=titre_page,
                    description=description, contenu=contenu, jsonld=jsonld)


# ---------------------------------------------------------------------------
# Pages chapitre
# ---------------------------------------------------------------------------

def construire_chapitre(ctx: dict, ch: dict) -> str:
    site = ctx["site"]
    prefixe = "../"
    classe = ch["_classe"]
    matiere = ch["_matiere"]
    nb_niveaux = len(ch["niveaux"])
    nb_activites = len(ch["activites"])
    nb_diags = len(ch["prerequis"])
    nb_comp = len(ch["competences"])
    etoile = etoile_favori("Chapitre avec une sélection de l'enseignant") if ch["contient_favori"] else ""
    fil = f'''<nav class="fil" aria-label="Fil d'Ariane">
  <ol class="fil__liste">
    <li><a href="../index.html">Accueil</a></li>
    <li><a href="../index.html?classe={e(ch["classe"])}#parcours">{e(classe["libelle"])}</a></li>
    <li><a href="../index.html?classe={e(ch["classe"])}&amp;matiere={e(ch["matiere"])}#parcours">{e(matiere["etiquette"])}</a></li>
    <li><span aria-current="page">{e(ch["titre"])}</span></li>
  </ol>
</nav>'''

    entete = f'''<header class="chapitre-entete">
  <div class="chapitre-entete__texte">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Parcours · Chapitre {ch["_numero_classe"]:02d}</p>
    <div class="chapitre-entete__badges">
      {badge_niveau(classe["court"])}{badge_matiere(ch["matiere"], ch["matiere_libelle"])}
      {etoile}
    </div>
    <h1 class="chapitre-entete__titre">{e(ch["titre"])}<span class="sr-only"> — {e(classe["libelle"])}, {e(matiere["etiquette"])}</span></h1>
    <p class="chapitre-entete__resume">{e(ch["resume"])}</p>
    <ul class="chapitre-entete__meta" aria-label="Repères du chapitre">
      <li><strong>{nb_niveaux}</strong> {pluriel(nb_niveaux, "niveau", "niveaux")}</li>
      <li><strong>{nb_activites}</strong> {pluriel(nb_activites, "activité")}</li>
      <li><strong>{nb_diags}</strong> {pluriel(nb_diags, "diagnostic")} {pluriel(nb_diags, "requis")}</li>
    </ul>
  </div>
  <aside class="chapitre-fiche" aria-label="Fiche de route du chapitre">
    <p class="chapitre-fiche__titre">Fiche de route</p>
    <dl class="chapitre-fiche__liste">
      <div><dt>Classe</dt><dd>{e(classe["court"])}</dd></div>
      <div><dt>Matière</dt><dd>{e(matiere["libelle"])}</dd></div>
      <div><dt>Niveaux</dt><dd>{nb_niveaux}</dd></div>
      <div><dt>Activités</dt><dd>{nb_activites}</dd></div>
      <div><dt>Diagnostics</dt><dd>{nb_diags}</dd></div>
      <div><dt>Compétences</dt><dd>{nb_comp}</dd></div>
    </dl>
    <p class="chapitre-fiche__note">À faire dans l'ordre, à son rythme.</p>
  </aside>
</header>'''

    # --- Prérequis
    if ch["prerequis"]:
        cartes = "".join(
            html_carte_diagnostic(d, prefixe, variante="prerequis", contexte_classe=ch["classe"], contexte_chapitre=ch["id"])
            for d in ch["prerequis"]
        )
        prerequis = f'''<section class="bloc bloc--prerequis" id="prerequis" aria-labelledby="titre-prerequis">
  <header class="bloc__entete">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Avant de commencer</p>
    <h2 class="bloc__titre" id="titre-prerequis">Prérequis</h2>
    <p class="bloc__intro">Ces diagnostics vérifient les notions utiles pour aborder le chapitre sereinement. Ils s'ouvrent avec votre classe préremplie et ne comptent pas pour une note.</p>
  </header>
  <div class="grille grille--prerequis">{cartes}</div>
</section>'''
    else:
        prerequis = '''<section class="bloc bloc--prerequis" id="prerequis" aria-labelledby="titre-prerequis">
  <header class="bloc__entete">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Avant de commencer</p>
    <h2 class="bloc__titre" id="titre-prerequis">Prérequis</h2>
  </header>
  <p class="bloc__vide">Aucun diagnostic n'est requis pour ce chapitre : vous pouvez commencer directement par le niveau 1.</p>
</section>'''

    # --- Parcours (stepper)
    etapes = []
    for niv in ch["niveaux"]:
        consigne = ""
        if niv["consigne"]:
            consigne = (
                f'<div class="etape__consigne"><p class="etape__consigne-label">{icone("liste")} Consigne</p>'
                f'<p class="etape__consigne-texte">{e(niv["consigne"])}</p></div>'
            )
        activites = "".join(html_activite_compacte(a, prefixe) for a in niv["activites"])
        etapes.append(f'''<li class="etape">
  <div class="etape__repere" aria-hidden="true"><span class="etape__num">{niv["numero"]}</span></div>
  <div class="etape__corps">
    <h3 class="etape__titre"><span class="etape__niveau-mot">Niveau {niv["numero"]}</span> {e(niv["titre"].removeprefix(f"Niveau {niv['numero']} — "))}</h3>
    <p class="etape__objectif">{e(niv["objectif"])}</p>
    {consigne}
    <div class="etape__activites">{activites}</div>
  </div>
</li>''')
    parcours = f'''<section class="bloc bloc--parcours" id="parcours-chapitre" aria-labelledby="titre-parcours-chapitre">
  <header class="bloc__entete">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Étape par étape</p>
    <h2 class="bloc__titre" id="titre-parcours-chapitre">Le parcours</h2>
    <p class="bloc__intro">Suivez les niveaux dans l'ordre. Chaque niveau précise l'objectif, la consigne et l'activité à ouvrir.</p>
  </header>
  <ol class="etapes">{"".join(etapes)}</ol>
</section>'''

    # --- Compétences
    if ch["competences"]:
        comps = "".join(f'<li><span class="competences__puce" aria-hidden="true">{icone("check")}</span><span>{e(c)}</span></li>' for c in ch["competences"])
        competences = f'''<section class="bloc bloc--competences" id="competences" aria-labelledby="titre-competences">
  <header class="bloc__entete">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Ce que l'on vise</p>
    <h2 class="bloc__titre" id="titre-competences">Compétences travaillées</h2>
  </header>
  <ul class="competences">{comps}</ul>
</section>'''
    else:
        competences = ""

    # --- Navigation chapitre précédent / suivant
    prec, suiv = ch.get("_precedent"), ch.get("_suivant")
    def carte_nav(c, sens: str) -> str:
        if c is None:
            return '<span class="chapitre-nav__vide" aria-hidden="true"></span>'
        fleche = icone("gauche") if sens == "prec" else icone("droite")
        label = "Chapitre précédent" if sens == "prec" else "Chapitre suivant"
        inner = (f'{fleche}<span class="chapitre-nav__texte"><span class="chapitre-nav__label">{label}</span>'
                 f'<span class="chapitre-nav__titre">{e(c["titre"])}</span>'
                 f'<span class="chapitre-nav__meta">{e(c["classe_court"])} · {e(c["matiere_libelle"])}</span></span>') if sens == "prec" else (
                 f'<span class="chapitre-nav__texte"><span class="chapitre-nav__label">{label}</span>'
                 f'<span class="chapitre-nav__titre">{e(c["titre"])}</span>'
                 f'<span class="chapitre-nav__meta">{e(c["classe_court"])} · {e(c["matiere_libelle"])}</span></span>{fleche}')
        return f'<a class="chapitre-nav__carte chapitre-nav__carte--{sens}" href="{e("../" + c["href"])}">{inner}</a>'
    nav = f'''<nav class="chapitre-nav" aria-label="Navigation entre les chapitres">
  <div class="chapitre-nav__grille">
    {carte_nav(prec, "prec")}
    {carte_nav(suiv, "suiv")}
  </div>
  <p class="chapitre-nav__liens">
    <a class="lien-fleche" href="../index.html#parcours">{icone("gauche")} Tous les parcours</a>
    <a class="lien-fleche" href="../activites.html">Toutes les activités{icone("fleche")}</a>
  </p>
</nav>'''

    contenu = f'''<div class="conteneur conteneur--chapitre">
  {fil}
  {entete}
  {prerequis}
  {parcours}
  {competences}
  {nav}
</div>'''

    jsonld = {
        "@context": "https://schema.org",
        "@type": "LearningResource",
        "name": ch["titre"],
        "description": ch["resume"],
        "url": url_absolue(ctx, ch["href"]),
        "inLanguage": "fr",
        "educationalLevel": classe["libelle"],
        "about": matiere["etiquette"],
        "isPartOf": {"@type": "WebSite", "name": site["nom"], "url": ctx["url_base"]},
        "teaches": ch["competences"],
    }
    titre_page = f"{ch['titre']} — {ch['classe_court']} {ch['matiere_libelle']} · {site['nom']}"
    suffixe_meta = f" Chapitre {ch['classe_court']} {ch['matiere_libelle']} : {nb_niveaux} {pluriel(nb_niveaux, 'niveau', 'niveaux')}, {nb_activites} {pluriel(nb_activites, 'activité')}."
    # La meta est tronquée à 175 caractères par coquille : on réserve la place du suffixe
    # « n niveaux, n activités » pour qu'il ne soit jamais coupé.
    description = tronquer(ch["resume"], 175 - len(suffixe_meta)) + suffixe_meta
    return coquille(ctx, ch["href"], page="chapitre", titre_page=titre_page,
                    description=description, contenu=contenu, jsonld=jsonld)



# ---------------------------------------------------------------------------
# Pages diagnostic (coquille statique + données embarquées pour diagnostic.js)
# ---------------------------------------------------------------------------

def donnees_diagnostic_embarquees(d: dict, donnees: dict) -> dict:
    classes_par_code = {c["code"]: c for c in donnees["classes"]}
    questions = []
    for q in d["questions"]:
        item = {
            "id": q["id"],
            "competence": q["competence"],
            "type": q["type"],
            "enonce": q["enonce"],
            "explication": q.get("explication", "") or "",
        }
        if q["type"] == "qcm":
            item["choix"] = list(q["choix"])
            item["reponse"] = q["reponse"]
        elif q["type"] == "numerique":
            item["reponse"] = q["reponse"]
            item["tolerance"] = q["tolerance"]
            if q.get("unite"):
                item["unite"] = q["unite"]
        elif q["type"] == "vrai_faux":
            item["reponse"] = q["reponse"]
        elif q["type"] == "texte":
            item["reponses"] = list(q["reponses"])
        questions.append(item)
    competences = []
    for comp in d["_competences_resolues"]:
        competences.append({
            "id": comp["id"],
            "libelle": comp["libelle"],
            "description": comp["description"],
            "activites": [
                {"id": a["id"], "titre": a["titre"], "href": "../" + a["href"], "classe": a["niveau"], "classe_court": (classes_par_code.get(a["niveau"]) or {}).get("court", a["niveau"])}
                for a in comp["activites"]
            ],
            "notes": list(comp["notes"]),
        })
    return {
        "id": d["id"],
        "slug": d["slug"],
        "titre": d["titre"],
        "sous_titre": d["sous_titre"],
        "description": d["description"],
        "matiere": d["matiere"],
        "matiere_libelle": d["_matiere_libelle"],
        "classe_export": d["classe_export"],
        "duree_min": d["duree_min"],
        "statut": d["statut"],
        "seuils": [{"code": s["code"], "libelle": s["libelle"], "min": s["min"]} for s in d["seuils"]],
        "competences": competences,
        "questions": questions,
        "classes": [{"code": c["code"], "court": c["court"], "libelle": c["libelle"]} for c in donnees["classes"]],
        "chapitres": [
            {
                "id": ch["id"],
                "titre": ch["titre"],
                "href": "../" + ch["href"],
                "classe": ch["classe"],
                "classe_court": ch["classe_court"],
                "matiere_libelle": ch["matiere_libelle"],
            }
            for ch in d["_chapitres"]
        ],
    }


def construire_diagnostic(ctx: dict, d: dict, donnees: dict) -> str:
    site = ctx["site"]
    prefixe = "../"
    couleur = d["_couleur"]
    nb_q = d["_nb_questions"]
    duree = str(d["duree_min"]).replace(".", ",")
    classes_chips = "".join(f'<span class="puce-classe">{e(c["court"])}</span>' for c in d["_classes_libelles"])
    options_datalist = "".join(
        f'<option value="{e(c["code"])}">{e(c["libelle"])}</option>' for c in donnees["classes"]
    )
    fil = f'''<nav class="fil" aria-label="Fil d'Ariane">
  <ol class="fil__liste">
    <li><a href="../index.html">Accueil</a></li>
    <li><a href="../index.html#diagnostics">Diagnostics</a></li>
    <li><span aria-current="page">{e(d["titre"])}</span></li>
  </ol>
</nav>'''

    comps = "".join(
        f'''<li class="competence-detail">
  <span class="competence-detail__num" aria-hidden="true">{i}</span>
  <div><h3 class="competence-detail__titre">{e(c["libelle"])}</h3><p class="competence-detail__desc">{e(c["description"])}</p></div>
</li>'''
        for i, c in enumerate(d["_competences_resolues"], 1)
    )
    consignes = "".join(f"<li>{e(c)}</li>" for c in d["consignes"])
    chapitres_lies = ""
    if d["_chapitres"]:
        liens = "".join(
            f'<li><a href="{e(prefixe + ch["href"])}?classe={e(ch["classe"])}&amp;chapitre={e(ch["id"])}">{e(ch["titre"])}'
            f'<span class="lien-contexte"> · {e(ch["classe_court"])} {e(ch["matiere_libelle"])}</span></a></li>'
            for ch in d["_chapitres"]
        )
        chapitres_lies = f'''<section class="diag-info__bloc" aria-labelledby="titre-utilise-avant">
  <h2 class="diag-info__titre" id="titre-utilise-avant">Utilisé avant</h2>
  <ul class="diag-chapitres">{liens}</ul>
</section>'''

    contenu = f'''<div class="conteneur conteneur--diag">
  {fil}
  <header class="diag-entete diag-entete--{couleur}">
      <div class="diag-entete__badges">
        <span class="badge badge--pilote">Diagnostic pilote</span>{badge_matiere(d["matiere"], d["_matiere_libelle"])}
        <span class="diag-entete__numero">Diagnostic {d["_numero"]:02d}</span>
      </div>
      <h1 class="diag-entete__titre">{e(d["titre"])}</h1>
      <p class="diag-entete__sous">{e(d["sous_titre"])}</p>
      <p class="diag-entete__description">{e(d["description"])}</p>
      <ul class="diag-entete__meta" aria-label="Repères du diagnostic">
        <li>{icone("horloge")} <strong>{e(duree)} min</strong></li>
        <li><strong>{nb_q}</strong> questions</li>
        <li><strong>{d["_nb_competences"]}</strong> compétences</li>
        <li><span class="diag-entete__meta-classes">Conseillé en {classes_chips}</span></li>
      </ul>
  </header>
  <div id="ecran-accueil">
    <noscript><p class="alerte-noscript">Ce diagnostic interactif nécessite JavaScript pour fonctionner. Activez-le dans votre navigateur, puis rechargez la page.</p></noscript>
    <div class="diag-grille">
      <aside class="demarrage" aria-labelledby="titre-demarrage">
        <span class="demarrage__scotch" aria-hidden="true"></span>
        <p class="demarrage__surtitre">Avant de commencer</p>
        <h2 class="demarrage__titre" id="titre-demarrage">Prêt à vous lancer ?</h2>
        <p class="demarrage__intro">Renseignez un nom ou un code élève, puis votre classe. Ces informations servent uniquement à identifier le bilan téléchargé.</p>
        <form class="demarrage__form" id="form-demarrage" novalidate>
          <div class="champ">
            <label class="champ__label" for="eleve">Nom ou code élève</label>
            <input class="champ__input" type="text" id="eleve" name="eleve" maxlength="60" autocomplete="off" spellcheck="false" aria-describedby="aide-eleve" placeholder="Ex. : Élève 12 ou Dupont">
            <p class="champ__aide" id="aide-eleve">Facultatif : sans nom saisi, le bilan sera anonyme.</p>
          </div>
          <div class="champ">
            <label class="champ__label" for="classe">Classe</label>
            <input class="champ__input" type="text" id="classe" name="classe" maxlength="20" autocomplete="off" list="liste-classes" placeholder="Ex. : 2BP, TermBP">
            <datalist id="liste-classes">{options_datalist}</datalist>
            <p class="champ__aide">Suggestion : {e(" / ".join(c["code"] for c in donnees["classes"]))}.</p>
          </div>
          <p class="demarrage__contexte" id="contexte-chapitre" hidden></p>
          <button class="btn btn--principal btn--grand demarrage__go" type="submit">Commencer le diagnostic{icone("fleche")}</button>
        </form>
        <p class="demarrage__note">{icone("cadenas")} Aucune donnée n'est envoyée : le bilan reste dans votre navigateur et dans le fichier téléchargé.</p>
        <p class="demarrage__pilote">Version pilote, à valider par l'enseignant avant usage en classe. Les réponses et explications sont dans la page : ce n'est pas un examen sécurisé.</p>
      </aside>
      <div class="diag-info">
        <section class="diag-info__bloc" aria-labelledby="titre-verifie">
          <h2 class="diag-info__titre" id="titre-verifie">Ce que vérifie ce diagnostic</h2>
          <ol class="competences-detail">{comps}</ol>
        </section>
        <section class="diag-info__bloc" aria-labelledby="titre-consignes">
          <h2 class="diag-info__titre" id="titre-consignes">Consignes</h2>
          <ul class="consignes-liste">{consignes}</ul>
        </section>
        {chapitres_lies}
      </div>
    </div>
  </div>
  <div id="zone-diagnostic" class="diag-zone" hidden></div>
</div>
<script type="application/json" id="donnees-diagnostic">{json_pour_script(donnees_diagnostic_embarquees(d, donnees))}</script>'''

    jsonld = {
        "@context": "https://schema.org",
        "@type": "Quiz",
        "name": d["titre"],
        "description": d["description"],
        "url": url_absolue(ctx, d["_href"]),
        "inLanguage": "fr",
        "educationalLevel": [c["libelle"] for c in d["_classes_libelles"]],
        "timeRequired": f"PT{d['duree_min']}M",
        "isAccessibleForFree": True,
        "about": d["_matiere_etiquette"],
    }
    titre_page = f"{d['titre']} — Diagnostic · {site['nom']}"
    description = f"{d['description']} {d['_nb_questions']} {pluriel(d['_nb_questions'], 'question')}, {duree} min environ. Bilan par compétence à télécharger."
    return coquille(ctx, d["_href"], page="diagnostic", titre_page=titre_page,
                    description=description, contenu=contenu, jsonld=jsonld,
                    scripts=["assets/diagnostic.js"], css=["assets/diagnostic.css"])


# ---------------------------------------------------------------------------
# Ressources générales (hors parcours) — données, page et teaser d'accueil
# ---------------------------------------------------------------------------

CHAMPS_PAGE_RESSOURCES = ["surtitre", "titre", "navigation", "intro", "meta_description"]
CHAMPS_RESSOURCE_PUBLICS = [
    "id", "fichier", "href", "groupe", "groupe_titre", "titre", "theme", "niveaux",
    "description", "astuce", "tags", "octets", "sha256", "sha256_source", "mtime",
    "vignette", "source", "remplacements",
]
MOTIFS_RESSOURCES = ("de", "cellules", "boulier", "regle")


def detecter_vignette_ressource(identifiant: str) -> str | None:
    for ext in ("webp", "jpg", "jpeg", "png"):
        p = DOSSIER_VIGNETTES / "ressources" / f"{identifiant}.{ext}"
        if p.is_file():
            return f"assets/vignettes/ressources/{p.name}"
    return None


def valider_ressources(rs) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    ou = "outils/ressources.json"
    if not isinstance(rs, dict):
        return [f"{ou} : objet JSON attendu"], warns
    for cle in ("page", "groupes", "ressources"):
        if cle not in rs:
            errs.append(f"{ou} : clé « {cle} » manquante")
    if errs:
        return errs, warns
    page = rs["page"]
    if not isinstance(page, dict):
        errs.append(f"{ou}.page : objet attendu")
    else:
        for cle in CHAMPS_PAGE_RESSOURCES:
            if not isinstance(page.get(cle), str) or not page.get(cle, "").strip():
                errs.append(f"{ou}.page.{cle} : chaîne non vide attendue")
    groupes = rs["groupes"]
    ids_groupes: list[str] = []
    if not isinstance(groupes, list) or not groupes:
        errs.append(f"{ou}.groupes : liste non vide attendue")
    else:
        for i, g in enumerate(groupes):
            go = f"{ou}.groupes[{i}]"
            if not isinstance(g, dict):
                errs.append(f"{go} : objet attendu")
                continue
            gid = g.get("id")
            if not isinstance(gid, str) or not RE_SLUG.match(gid):
                errs.append(f"{go}.id : minuscules, chiffres et tirets attendus (reçu : {gid!r})")
            elif gid in ids_groupes:
                errs.append(f"{ou} : id de groupe « {gid} » en double")
            else:
                ids_groupes.append(gid)
            for cle in ("titre", "resume"):
                if not isinstance(g.get(cle), str) or not g.get(cle, "").strip():
                    errs.append(f"{go}.{cle} : chaîne non vide attendue")
    ressources = rs["ressources"]
    ids: set[str] = set()
    fichiers: set[str] = set()
    if not isinstance(ressources, list) or not ressources:
        errs.append(f"{ou}.ressources : liste non vide attendue")
    else:
        for i, r in enumerate(ressources):
            ro = f"{ou}.ressources[{i}]"
            if not isinstance(r, dict):
                errs.append(f"{ro} : objet attendu")
                continue
            rid = r.get("id")
            if not isinstance(rid, str) or not RE_SLUG.match(rid):
                errs.append(f"{ro}.id : minuscules, chiffres et tirets attendus (reçu : {rid!r})")
            elif rid in ids:
                errs.append(f"{ou} : id de ressource « {rid} » en double")
            else:
                ids.add(rid)
            fichier = r.get("fichier")
            if (not isinstance(fichier, str) or not fichier.strip() or "/" in fichier or "\\" in fichier
                    or ".." in fichier or not fichier.lower().endswith(".html")):
                errs.append(f"{ro}.fichier : nom de fichier .html simple attendu (reçu : {fichier!r})")
            elif fichier in fichiers:
                errs.append(f"{ou} : fichier « {fichier} » en double")
            else:
                fichiers.add(fichier)
            source = r.get("source")
            if not isinstance(source, str) or not source.strip() or Path(source).is_absolute():
                errs.append(f"{ro}.source : chemin relatif non vide attendu")
            if r.get("groupe") not in ids_groupes:
                errs.append(f"{ro}.groupe inconnu : {r.get('groupe')!r}")
            for cle in ("titre", "theme", "niveaux", "description"):
                if not isinstance(r.get(cle), str) or not r.get(cle, "").strip():
                    errs.append(f"{ro}.{cle} : chaîne non vide attendue")
            tags = r.get("tags")
            if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
                errs.append(f"{ro}.tags : liste de chaînes non vides attendue")
            elif not (3 <= len(tags) <= 6):
                warns.append(f"{ro}.tags : {len(tags)} mot(s)-clé(s) (3 à 6 attendus)")
            if "astuce" in r and r["astuce"] is not None:
                if not isinstance(r["astuce"], str):
                    errs.append(f"{ro}.astuce : chaîne attendue")
                elif not r["astuce"].strip():
                    warns.append(f"{ro}.astuce : vide, ignorée")
            if "motif" in r and r["motif"] not in MOTIFS_RESSOURCES:
                warns.append(f"{ro}.motif inconnu ({r['motif']!r}) : motif par défaut utilisé")
            rem = r.get("remplacements", [])
            if rem is None:
                rem = []
            if not isinstance(rem, list):
                errs.append(f"{ro}.remplacements : liste attendue")
            else:
                for j, rep in enumerate(rem):
                    if (not isinstance(rep, dict) or not isinstance(rep.get("de"), str) or not rep.get("de")
                            or not isinstance(rep.get("vers"), str)):
                        errs.append(f"{ro}.remplacements[{j}] : objet {{de, vers}} avec chaînes non vides attendu")
    return errs, warns


def resoudre_ressources(rs: dict, lycee_root: Path) -> dict:
    """Valide outils/ressources.json, prépare les fichiers publiés (remplacements) et les métadonnées."""
    errs, warns = valider_ressources(rs)
    for w in warns:
        avertir(w)
    if errs:
        raise ErreurBuild("Erreurs dans outils/ressources.json :\n  - " + "\n  - ".join(errs))
    page = rs["page"]
    groupes = rs["groupes"]
    groupe_par_id = {g["id"]: g for g in groupes}
    rang_groupe = {g["id"]: i for i, g in enumerate(groupes)}
    records: list[dict] = []
    erreurs: list[str] = []
    for rang, r in enumerate(rs["ressources"]):
        rid = r["id"]
        chemin = lycee_root / r["source"]
        if not chemin.is_file():
            erreurs.append(f"{rid} : source introuvable ({chemin})")
            continue
        try:
            brut = chemin.read_bytes()
            stat = chemin.stat()
            texte = brut.decode("utf-8")
        except OSError as exc:
            erreurs.append(f"{rid} : lecture impossible ({chemin}) : {exc}")
            continue
        except UnicodeDecodeError:
            erreurs.append(f"{rid} : la source n'est pas en UTF-8 ({chemin})")
            continue
        remplacements = r.get("remplacements") or []
        for rep in remplacements:
            de, vers = rep["de"], rep["vers"]
            if texte.count(de) == 0:
                erreurs.append(f"{rid} : remplacement introuvable dans la source ({de[:70]!r})")
            else:
                texte = texte.replace(de, vers)
            for cible_rel in re.findall(r'(?:src|href)\s*=\s*["\'](\.\./assets/[^"\']+)["\']', vers):
                cible = (DOSSIER_RESSOURCES / cible_rel).resolve()
                if not cible.is_file():
                    erreurs.append(f"{rid} : le remplacement pointe vers un fichier absent : {cible_rel} ({cible})")
        for url in re.findall(r'(?:src|href)\s*=\s*["\'](https?://[^"\']+)["\']', texte):
            if not re.match(r"https?://fonts\.(googleapis|gstatic)\.com(?:/|$)", url):
                avertir(f"ressource {rid} : dépendance externe restante dans le fichier publié : {url}")
        if "cdn.tailwindcss.com" in texte:
            avertir(f"ressource {rid} : le CDN Tailwind est encore référencé après remplacements")
        sortie = texte.encode("utf-8")
        try:
            source_rel = chemin.resolve().relative_to(lycee_root.resolve()).as_posix()
        except ValueError:
            source_rel = r["source"]
        mtime = dt.datetime.fromtimestamp(stat.st_mtime).date().isoformat()
        motif = r.get("motif") if r.get("motif") in MOTIFS_RESSOURCES else None
        if motif is None:
            if rid == "jeu-de-la-vie":
                motif = "cellules"
            elif r["groupe"] == "outils":
                motif = "boulier" if rid == "boulier" else "regle"
            else:
                motif = "de"
        rec = {
            "id": rid,
            "fichier": r["fichier"],
            "href": "ressources/" + r["fichier"],
            "groupe": r["groupe"],
            "groupe_titre": groupe_par_id[r["groupe"]]["titre"],
            "titre": r["titre"],
            "theme": r["theme"],
            "niveaux": r["niveaux"],
            "description": r["description"],
            "astuce": (r.get("astuce").strip() if isinstance(r.get("astuce"), str) and r.get("astuce").strip() else None),
            "tags": list(r["tags"]),
            "octets": len(sortie),
            "sha256": hashlib.sha256(sortie).hexdigest(),
            "sha256_source": hashlib.sha256(brut).hexdigest(),
            "mtime": mtime,
            "vignette": detecter_vignette_ressource(rid),
            "source": source_rel,
            "remplacements": [{"de": x["de"], "vers": x["vers"]} for x in remplacements],
            "_octets_publies": sortie,
            "_motif": motif,
            "_rang": rang,
            "_polices_externes": ("fonts.googleapis.com" in texte or "fonts.gstatic.com" in texte),
        }
        rec["_poids"] = poids_ko(rec["octets"])
        rec["_date_courte"] = date_fr(rec["mtime"], court=True)
        records.append(rec)
    if erreurs:
        raise ErreurBuild("Erreurs dans les ressources générales :\n  - " + "\n  - ".join(erreurs))
    if not records:
        raise ErreurBuild("Aucune ressource exploitable : vérifiez outils/ressources.json et les sources.")
    ordre = {g["id"]: i for i, g in enumerate(groupes)}
    records.sort(key=lambda x: (ordre[x["groupe"]], x["_rang"]))
    groupes_publics = []
    for g in groupes:
        n = sum(1 for x in records if x["groupe"] == g["id"])
        groupes_publics.append({"id": g["id"], "titre": g["titre"], "resume": g["resume"], "nb_ressources": n})
    return {
        "page": page,
        "groupes": groupes_publics,
        "records": records,
        "total": {"ressources": len(records), "octets": sum(x["octets"] for x in records)},
        "nb_polices": sum(1 for x in records if x["_polices_externes"]),
    }


def copier_ressources(records: list[dict]) -> list[str]:
    DOSSIER_RESSOURCES.mkdir(parents=True, exist_ok=True)
    attendus = {r["fichier"] for r in records}
    for r in records:
        (DOSSIER_RESSOURCES / r["fichier"]).write_bytes(r["_octets_publies"])
    supprimes = []
    for p in sorted(DOSSIER_RESSOURCES.glob("*.html")):
        if p.name not in attendus:
            p.unlink()
            supprimes.append(p.name)
    return supprimes


def svg_motif_ressource(motif: str) -> str:
    """Motif décoratif du visuel de repli (aucune vignette disponible)."""
    if motif == "cellules":
        vivantes = {(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)}
        cases = []
        for ligne in range(5):
            for colonne in range(5):
                x = 12 + colonne * 24
                y = 12 + ligne * 24
                if (ligne, colonne) in vivantes:
                    cases.append(f'<rect x="{x}" y="{y}" width="20" height="20" rx="4" fill="#ffffff" stroke="#111111" stroke-width="2.5"/>')
                else:
                    cases.append(f'<rect x="{x}" y="{y}" width="20" height="20" rx="4" fill="none" stroke="#ffffff" stroke-opacity=".38" stroke-width="1.5"/>')
        return ('<svg class="repli__motif repli__motif--cellules" viewBox="0 0 140 140" aria-hidden="true" focusable="false">'
                + "".join(cases) + "</svg>")
    if motif == "boulier":
        morceaux = [
            '<rect x="17" y="16" width="132" height="114" rx="12" fill="#111111" opacity=".5"/>',
            '<rect x="10" y="8" width="132" height="114" rx="12" fill="#ffffff" stroke="#111111" stroke-width="4"/>',
        ]
        for x in (46, 72, 98, 124):
            morceaux.append(f'<path d="M{x} 22V108" fill="none" stroke="#111111" stroke-width="3"/>')
        for i, x in enumerate((46, 72, 98, 124)):
            for j, y in enumerate((38, 60, 82, 102)):
                couleur = "#ff5a36" if (i + j) % 2 == 0 else "#111111"
                morceaux.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{couleur}" stroke="#111111" stroke-width="2.5"/>')
        return ('<svg class="repli__motif repli__motif--boulier" viewBox="0 0 160 140" aria-hidden="true" focusable="false">'
                + "".join(morceaux) + "</svg>")
    if motif == "regle":
        morceaux = [
            '<rect x="18" y="38" width="276" height="46" rx="8" fill="#111111" opacity=".5"/>',
            '<rect x="10" y="28" width="276" height="46" rx="8" fill="#ffffff" stroke="#111111" stroke-width="4"/>',
        ]
        traits = []
        for k, x in enumerate(range(26, 280, 14)):
            longueur = 16 if k % 3 == 0 else 9
            traits.append(f'<path d="M{x} 30v{longueur}" stroke="#111111" stroke-width="2.6" stroke-linecap="round"/>')
        morceaux.append("<g>" + "".join(traits) + "</g>")
        morceaux.append('<rect x="196" y="20" width="18" height="62" rx="5" fill="#ff5a36" stroke="#111111" stroke-width="3"/>')
        return ('<svg class="repli__motif repli__motif--regle" viewBox="0 0 300 100" aria-hidden="true" focusable="false">'
                + "".join(morceaux) + "</svg>")
    return ('<svg class="repli__motif repli__motif--de" viewBox="0 0 140 140" aria-hidden="true" focusable="false">'
            '<rect x="34" y="36" width="82" height="82" rx="16" fill="#111111" opacity=".55"/>'
            '<rect x="22" y="22" width="82" height="82" rx="16" fill="#ffffff" stroke="#111111" stroke-width="4"/>'
            '<g fill="#111111"><circle cx="43" cy="43" r="6"/><circle cx="83" cy="43" r="6"/><circle cx="63" cy="63" r="6"/><circle cx="43" cy="83" r="6"/><circle cx="83" cy="83" r="6"/></g>'
            "</svg>")


def html_repli_ressource(rec: dict) -> str:
    return (
        f'<div class="repli repli--r-{e(rec["groupe"])} repli--motif-{e(rec["_motif"])}" aria-hidden="true">'
        f'<span class="repli__matiere">{e(rec["groupe_titre"])}</span>'
        f'{svg_motif_ressource(rec["_motif"])}'
        f'<span class="repli__formule">Hors parcours</span></div>'
    )


def html_carte_ressource(rec: dict, prefixe: str) -> str:
    tags = list(rec["tags"])
    visibles = tags[:4]
    chips = "".join(f'<li class="tag">{e(t)}</li>' for t in visibles)
    if len(tags) > 4:
        chips += f'<li class="tag tag--plus" title="{e(", ".join(tags[4:]))}">+{len(tags) - 4}</li>'
    img = ""
    if rec["vignette"]:
        img = (
            f'<img class="carte__vignette" src="{e(prefixe + rec["vignette"])}" alt="" width="720" height="450"'
            ' loading="lazy" decoding="async">'
        )
    astuce = ""
    if rec.get("astuce"):
        astuce = f'<p class="carte__astuce"><span class="carte__astuce-label">Astuce</span><span>{e(rec["astuce"])}</span></p>'
    href = e(prefixe + rec["href"])
    return f'''<article class="carte carte--ressource carte--r-{e(rec["groupe"])}" id="ressource-{e(rec["id"])}" data-id="{e(rec["id"])}" data-groupe="{e(rec["groupe"])}">
  <div class="carte__media">{html_repli_ressource(rec)}{img}</div>
  <div class="carte__corps">
    <p class="badges"><span class="badge badge--r-{e(rec["groupe"])}">{e(rec["groupe_titre"])}</span><span class="badge badge--niveau-ressource">{e(rec["niveaux"])}</span></p>
    <p class="carte__theme"><span class="carte__puce" aria-hidden="true"></span>{e(rec["theme"])}</p>
    <h3 class="carte__titre">{e(rec["titre"])}</h3>
    <p class="carte__description">{e(rec["description"])}</p>
    {astuce}
    <ul class="tags" aria-label="Mots-clés">{chips}</ul>
    <p class="carte__meta"><span>{e(rec["_poids"])}</span><span aria-hidden="true">·</span><span>Mis à jour le <time datetime="{e(rec["mtime"])}">{e(rec["_date_courte"])}</time></span></p>
    <div class="carte__actions">
      <a class="btn btn--principal btn--petit carte__lien" href="{href}" target="_blank" rel="noopener">Ouvrir<span class="sr-only"> : {e(rec["titre"])} (nouvel onglet)</span>{icone("externe")}</a>
      <a class="btn btn--secondaire btn--petit carte__dl" href="{href}" download="{e(rec["fichier"])}">Télécharger<span class="sr-only"> : {e(rec["titre"])} (fichier HTML, {e(rec["_poids"])})</span>{icone("telecharger")}</a>
    </div>
  </div>
</article>'''


def svg_mini_ressource(motif: str) -> str:
    """Petit motif pour les fiches du teaser d'accueil."""
    if motif == "regle":
        traits = "".join(
            f'<path d="M{x} 34v{14 if k % 3 == 0 else 8}" stroke="#111111" stroke-width="2.6" stroke-linecap="round"/>'
            for k, x in enumerate(range(26, 280, 16))
        )
        return ('<svg class="mini-ressource__motif" viewBox="0 0 300 100" aria-hidden="true" focusable="false">'
                '<rect x="14" y="34" width="276" height="46" rx="8" fill="#111111" opacity=".45"/>'
                '<rect x="6" y="24" width="276" height="46" rx="8" fill="#ffffff" stroke="#111111" stroke-width="4"/>'
                + traits +
                '<rect x="196" y="16" width="18" height="62" rx="5" fill="#ff5a36" stroke="#111111" stroke-width="3"/></svg>')
    return ('<svg class="mini-ressource__motif" viewBox="0 0 140 140" aria-hidden="true" focusable="false">'
            '<rect x="34" y="36" width="82" height="82" rx="16" fill="#111111" opacity=".45"/>'
            '<rect x="22" y="22" width="82" height="82" rx="16" fill="#ffffff" stroke="#111111" stroke-width="4"/>'
            '<g fill="#111111"><circle cx="43" cy="43" r="6"/><circle cx="83" cy="43" r="6"/><circle cx="63" cy="63" r="6"/><circle cx="43" cy="83" r="6"/><circle cx="83" cy="83" r="6"/></g>'
            "</svg>")


def construire_teaser_ressources(ctx: dict, rs: dict) -> str:
    page = rs["page"]
    groupes = rs["groupes"]
    total = rs["total"]["ressources"]
    chips = "".join(
        f'<li class="teaser-ressources__chip teaser-ressources__chip--{e(g["id"])}"><strong>{g["nb_ressources"]}</strong> {e(g["titre"].lower())}</li>'
        for g in groupes
    )
    minis = []
    for g in groupes[:2]:
        motif = "regle" if g["id"] == "outils" else "de"
        minis.append(
            f'<div class="mini-ressource mini-ressource--{e(g["id"])}">'
            f'<span class="mini-ressource__groupe">{e(g["titre"])}</span>'
            f'<strong class="mini-ressource__nb">{g["nb_ressources"]}</strong>'
            f'{svg_mini_ressource(motif)}</div>'
        )
    return f'''<section class="teaser-ressources" id="ressources" aria-labelledby="titre-teaser-ressources">
  <div class="conteneur">
    <div class="teaser-ressources__carte">
      <div class="teaser-ressources__texte">
        <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>{e(page["surtitre"])}</p>
        <h2 class="section__titre" id="titre-teaser-ressources">{e(page["titre"])}</h2>
        <p class="section__intro">{e(page["intro"])}</p>
        <ul class="teaser-ressources__chips">{chips}</ul>
        <p class="teaser-ressources__actions"><a class="btn btn--principal btn--grand" href="ressources.html">Explorer les ressources générales{icone("fleche")}</a><span class="teaser-ressources__total">{total} ressources hors parcours</span></p>
      </div>
      <div class="teaser-ressources__vignettes" aria-hidden="true">{"".join(minis)}</div>
    </div>
  </div>
</section>'''


def construire_ressources(ctx: dict, rs: dict) -> str:
    site = ctx["site"]
    page = rs["page"]
    groupes = rs["groupes"]
    records = rs["records"]
    total = rs["total"]["ressources"]
    nb_polices = rs["nb_polices"]
    meta_groupes = "".join(
        f'<li><span>{e(g["titre"])}</span> <strong>{g["nb_ressources"]}</strong></li>' for g in groupes
    )
    sommaire = "".join(
        f'<a class="sommaire-ressources__lien sommaire-ressources__lien--{e(g["id"])}" href="#groupe-{e(g["id"])}">'
        f'<span class="sommaire-ressources__puce" aria-hidden="true"></span>{e(g["titre"])}<strong>{g["nb_ressources"]}</strong></a>'
        for g in groupes
    )
    fiche_lignes = "".join(
        f'<div><dt>{e(g["titre"])}</dt><dd>{g["nb_ressources"]}</dd></div>' for g in groupes
    ) + '<div><dt>Installation</dt><dd>0</dd></div><div><dt>Compte</dt><dd>0</dd></div>'

    blocs = []
    for i, g in enumerate(groupes):
        cartes = "".join(html_carte_ressource(r, "") for r in records if r["groupe"] == g["id"])
        n = g["nb_ressources"]
        blocs.append(f'''<section class="groupe-ressources" id="groupe-{e(g["id"])}" data-groupe="{e(g["id"])}" aria-labelledby="titre-groupe-{e(g["id"])}">
  <header class="groupe-ressources__entete">
    <span class="groupe-ressources__index" aria-hidden="true">{i + 1:02d}</span>
    <h2 class="groupe-ressources__titre" id="titre-groupe-{e(g["id"])}">{e(g["titre"])}</h2>
    <p class="groupe-ressources__compte">{n} {pluriel(n, "ressource")}</p>
  </header>
  <p class="groupe-ressources__resume">{e(g["resume"])}</p>
  <div class="grille grille--ressources">{cartes}</div>
</section>''')

    polices = ""
    if nb_polices:
        polices = (
            f" {nb_polices} {pluriel(nb_polices, 'ressource')} "
            f"{'charge' if nb_polices == 1 else 'chargent'} des polices Google Fonts de façon facultative : "
            "sans réseau, elles s'affichent avec les polices système."
        )

    contenu = f'''<section class="hero-ressources" aria-labelledby="titre-ressources">
  <div class="conteneur hero-ressources__grille">
    <div class="hero-ressources__texte">
      <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>{e(page["surtitre"])}</p>
      <h1 class="hero-ressources__titre" id="titre-ressources">{e(page["titre"])}</h1>
      <p class="hero-ressources__intro">{e(page["intro"])}</p>
      <ul class="hero-ressources__meta" aria-label="En chiffres">
        <li><strong>{total}</strong> {pluriel(total, "ressource")}</li>{meta_groupes}
      </ul>
      <nav class="sommaire-ressources" aria-label="Aller aux groupes de ressources">{sommaire}</nav>
    </div>
    <aside class="hero-ressources__fiche" aria-label="En bref">
      <span class="hero-ressources__scotch" aria-hidden="true"></span>
      <p class="hero-ressources__fiche-titre">Fiche mémo</p>
      <dl class="hero-ressources__fiche-liste">{fiche_lignes}</dl>
      <p class="hero-ressources__fiche-note">à explorer librement !</p>
    </aside>
  </div>
</section>
<div class="catalogue-ressources">
  <div class="conteneur">
    {"".join(blocs)}
  </div>
</div>
<div class="guide-ressources">
  <div class="conteneur">
    <aside class="guide__note" aria-label="Bon à savoir">
      <span class="guide__note-icone" aria-hidden="true">{icone("cadenas", "ico ico--grand")}</span>
      <div>
        <p class="guide__note-titre">Hors parcours, mais dans le même esprit.</p>
        <p>Ces ressources ne sont rattachées à aucun chapitre et ne sont pas suivies par les diagnostics. Ouvrez-les dans un nouvel onglet ou téléchargez le fichier HTML pour travailler hors connexion.{e(polices)} Aucune donnée n'est envoyée à un serveur.</p>
        <p><a class="lien-fleche" href="index.html#parcours">Voir les parcours par classe{icone("fleche")}</a></p>
      </div>
    </aside>
  </div>
</div>'''

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": page["titre"],
        "description": page["meta_description"],
        "url": url_absolue(ctx, "ressources.html"),
        "inLanguage": "fr",
        "isPartOf": {"@type": "WebSite", "name": site["nom"], "url": ctx["url_base"]},
        "mainEntity": {
            "@type": "ItemList",
            "name": page["titre"],
            "numberOfItems": total,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": r["titre"],
                    "url": url_absolue(ctx, r["href"]),
                }
                for i, r in enumerate(records)
            ],
        },
    }
    titre_page = f"{page['titre']} · {site['nom']}"
    return coquille(ctx, "ressources.html", page="ressources", titre_page=titre_page,
                    description=page["meta_description"], contenu=contenu, jsonld=jsonld)


def ressource_publique(rec: dict) -> dict:
    return {cle: rec[cle] for cle in CHAMPS_RESSOURCE_PUBLICS}


# ---------------------------------------------------------------------------
# Manifestes JSON publics
# ---------------------------------------------------------------------------

def diagnostic_public(d: dict) -> dict:
    return {
        "id": d["id"],
        "slug": d["slug"],
        "href": d["_href"],
        "titre": d["titre"],
        "sous_titre": d["sous_titre"],
        "description": d["description"],
        "matiere": d["matiere"],
        "matiere_libelle": d["_matiere_libelle"],
        "classes": list(d["classes"]),
        "classe_export": d["classe_export"],
        "duree_min": d["duree_min"],
        "statut": d["statut"],
        "consignes": list(d["consignes"]),
        "seuils": [{"code": s["code"], "libelle": s["libelle"], "min": s["min"]} for s in d["seuils"]],
        "nb_questions": d["_nb_questions"],
        "nb_competences": d["_nb_competences"],
        "competences": [
            {
                "id": c["id"],
                "libelle": c["libelle"],
                "description": c["description"],
                "remediations": {
                    "activites": [{"id": a["id"], "titre": a["titre"], "href": a["href"]} for a in c["activites"]],
                    "notes": list(c["notes"]),
                },
            }
            for c in d["_competences_resolues"]
        ],
    }


def chapitre_public(ch: dict) -> dict:
    return {
        "id": ch["id"],
        "href": ch["href"],
        "classe": ch["classe"],
        "classe_libelle": ch["classe_libelle"],
        "classe_court": ch["classe_court"],
        "matiere": ch["matiere"],
        "matiere_libelle": ch["matiere_libelle"],
        "matiere_etiquette": ch["matiere_etiquette"],
        "titre": ch["titre"],
        "resume": ch["resume"],
        "ordre": ch["ordre"],
        "prerequis": [
            {"id": p["id"], "slug": p["slug"], "href": p["_href"], "titre": p["titre"], "duree_min": p["duree_min"]}
            for p in ch["prerequis"]
        ],
        "competences": list(ch["competences"]),
        "niveaux": [
            {
                "id": niv["id"],
                "numero": niv["numero"],
                "titre": niv["titre"],
                "objectif": niv["objectif"],
                "consigne": niv["consigne"],
                "activites": [
                    {
                        "id": a["id"],
                        "titre": a["titre"],
                        "href": a["href"],
                        "vignette": a["vignette"],
                        "livrable": a["livrable"],
                        "favori": a["favori"],
                    }
                    for a in niv["activites"]
                ],
            }
            for niv in ch["niveaux"]
        ],
        "nb_niveaux": len(ch["niveaux"]),
        "nb_activites": len(ch["activites"]),
        "contient_favori": ch["contient_favori"],
    }


# ---------------------------------------------------------------------------
# Copie de l'application Analyse_Evaluations
# ---------------------------------------------------------------------------

PAGE_APP_INDISPONIBLE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analyse_Evaluations — application non disponible</title>
<style>
  body {{ margin:0; min-height:100vh; display:grid; place-items:center; background:#ffffff; color:#111111;
         font:16px/1.6 "Fira Sans", "Segoe UI", system-ui, sans-serif; padding:24px; }}
  main {{ max-width:620px; background:#ffffff; border:2px solid #111111; padding:28px 30px; }}
  h1 {{ font-family:"Fira Sans Condensed", "Fira Sans", "Segoe UI", sans-serif; font-weight:800;
        letter-spacing:-.02em; font-size:1.7rem; margin:0 0 12px; }}
  a {{ color:#111111; font-weight:700; text-decoration-color:#b62d15; }}
  code {{ background:#f1f1f1; padding:2px 6px; font-family:"JetBrains Mono","DejaVu Sans Mono",monospace; }}
</style>
</head>
<body>
<main>
  <h1>Application non disponible</h1>
  <p>La copie de l'application <strong>Analyse_Evaluations</strong> n'a pas pu être générée lors du dernier build
  (fichier source introuvable). Les bilans téléchargés depuis les diagnostics restent importables dès que
  l'application est de nouveau copiée dans <code>enseignant/analyse-evaluations.html</code>.</p>
  <p><a href="../enseignant/index.html">← Retour à l'espace enseignant</a></p>
</main>
</body>
</html>
"""


def copier_app_analyse(lycee_root: Path) -> tuple[str, str]:
    """Copie l'app depuis LycéePro ; retourne (état, message)."""
    source = lycee_root / APP_ANALYSE_SOURCE
    cible = APP_ANALYSE_CIBLE
    cible.parent.mkdir(parents=True, exist_ok=True)
    if source.is_file():
        try:
            shutil.copy2(source, cible)
            return "copiee", f"Analyse_Evaluations copiée depuis {source}"
        except OSError as exc:
            if cible.is_file():
                return "conservee", f"copie de l'application impossible ({exc}) : copie existante conservée"
            cible.write_text(PAGE_APP_INDISPONIBLE, encoding="utf-8")
            return "indisponible", f"copie de l'application impossible ({exc}) : page de repli générée"
    if cible.is_file():
        return "conservee", f"application source introuvable ({source}) : copie existante conservée"
    cible.write_text(PAGE_APP_INDISPONIBLE, encoding="utf-8")
    return "indisponible", f"application source introuvable ({source}) : page de repli générée"


# ---------------------------------------------------------------------------
# Orchestration du build
# ---------------------------------------------------------------------------

def ecrire_texte(chemin: Path, contenu: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(contenu, encoding="utf-8", newline="\n")


def ecrire_json(chemin: Path, donnees) -> None:
    ecrire_texte(chemin, json.dumps(donnees, ensure_ascii=False, indent=2) + "\n")


def copier_simulations(sims: list[dict]) -> list[str]:
    """Publie chaque simulation sous son nom public et supprime les fichiers obsolètes."""
    DOSSIER_SIMULATIONS.mkdir(parents=True, exist_ok=True)
    attendus = {s["fichier_public"] for s in sims}
    for s in sims:
        shutil.copy2(s["_chemin_source"], DOSSIER_SIMULATIONS / s["fichier_public"])
    supprimes = []
    for p in sorted(DOSSIER_SIMULATIONS.glob("*.html")):
        if p.name not in attendus:
            p.unlink()
            supprimes.append(p.name)
    return supprimes


def nettoyer_pages(dossier: Path, attendus: set[str]) -> list[str]:
    supprimes = []
    if dossier.is_dir():
        for p in sorted(dossier.glob("*.html")):
            if p.name not in attendus:
                p.unlink()
                supprimes.append(p.name)
    return supprimes


def afficher_chemin(p: Path) -> str:
    try:
        return p.resolve().relative_to(RACINE).as_posix()
    except ValueError:
        return str(p)



# ---------------------------------------------------------------------------
# Simulations à venir (emplacements réservés, hors parcours)
# ---------------------------------------------------------------------------

RE_EMPLACEMENT_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def valider_emplacements(emp, ids_chapitres: set[str]) -> list[str]:
    """Valide outils/emplacements.json (page « Simulations à venir »)."""
    errs: list[str] = []
    ou = "outils/emplacements.json"
    if not isinstance(emp, dict):
        return [f"{ou} : objet JSON attendu"]
    for cle in ("version", "genere_le", "titre", "intro", "note", "sections"):
        if cle not in emp:
            errs.append(f"{ou} : champ « {cle} » manquant")
    if errs:
        return errs
    for cle in ("titre", "intro", "note"):
        if not isinstance(emp[cle], str) or not emp[cle].strip():
            errs.append(f"{ou}.{cle} : chaîne non vide attendue")
    if not isinstance(emp["sections"], list) or not emp["sections"]:
        errs.append(f"{ou}.sections : liste non vide attendue")
        return errs
    ids: set[str] = set()
    ids_sections: set[str] = set()
    for i, section in enumerate(emp["sections"]):
        ous = f"{ou}.sections[{i}]"
        if not isinstance(section, dict):
            errs.append(f"{ous} : objet attendu")
            continue
        for cle in ("id", "classe", "classe_libelle", "classe_statut", "matiere", "matiere_libelle", "emplacements"):
            if cle not in section:
                errs.append(f"{ous}.{cle} : champ manquant")
        sid = section.get("id")
        if not isinstance(sid, str) or not RE_EMPLACEMENT_ID.match(sid):
            errs.append(f"{ous}.id : identifiant en minuscules, chiffres et tirets attendu")
        elif sid in ids_sections:
            errs.append(f"{ous}.id : identifiant « {sid} » en double")
        else:
            ids_sections.add(sid)
        if section.get("matiere") not in ("Ma", "Sc"):
            errs.append(f"{ous}.matiere : code Ma ou Sc attendu")
        if section.get("classe_statut") not in ("publiee", "en_preparation"):
            errs.append(f"{ous}.classe_statut : publiee ou en_preparation attendu")
        for cle in ("classe", "classe_libelle", "matiere_libelle"):
            if not isinstance(section.get(cle), str) or not section.get(cle, "").strip():
                errs.append(f"{ous}.{cle} : chaîne non vide attendue")
        emps = section.get("emplacements")
        if not isinstance(emps, list) or not emps:
            errs.append(f"{ous}.emplacements : liste non vide attendue")
            continue
        for j, x in enumerate(emps):
            oux = f"{ous}.emplacements[{j}]"
            if not isinstance(x, dict):
                errs.append(f"{oux} : objet attendu")
                continue
            for cle in ("id", "classe", "matiere", "chapitre", "titre", "theme", "objectif", "modules_bo", "capacites", "connaissances", "ordre"):
                if cle not in x:
                    errs.append(f"{oux}.{cle} : champ manquant")
            xid = x.get("id")
            if not isinstance(xid, str) or not RE_EMPLACEMENT_ID.match(xid):
                errs.append(f"{oux}.id : identifiant en minuscules, chiffres et tirets attendu")
            elif xid in ids:
                errs.append(f"{oux}.id : identifiant « {xid} » en double")
            else:
                ids.add(xid)
            for cle in ("chapitre", "titre", "theme", "objectif"):
                if not isinstance(x.get(cle), str) or not x.get(cle, "").strip():
                    errs.append(f"{oux}.{cle} : chaîne non vide attendue")
            if x.get("classe") != section.get("classe"):
                errs.append(f"{oux}.classe : doit correspondre à la section ({section.get('classe')!r})")
            if x.get("matiere") != section.get("matiere"):
                errs.append(f"{oux}.matiere : doit correspondre à la section ({section.get('matiere')!r})")
            for cle in ("modules_bo", "capacites", "connaissances"):
                val = x.get(cle)
                if not isinstance(val, list) or not val or not all(isinstance(v, str) and v.strip() for v in val):
                    errs.append(f"{oux}.{cle} : liste non vide de chaînes non vides attendue")
            if not isinstance(x.get("ordre"), int) or isinstance(x.get("ordre"), bool):
                errs.append(f"{oux}.ordre : entier attendu")
            cp = x.get("chapitre_publie", False)
            if not isinstance(cp, bool):
                errs.append(f"{oux}.chapitre_publie : booléen attendu")
            slug = x.get("chapitre_slug")
            if cp:
                if not isinstance(slug, str) or not slug.strip():
                    errs.append(f"{oux}.chapitre_slug : requis quand chapitre_publie est vrai")
                elif slug not in ids_chapitres:
                    errs.append(f"{oux}.chapitre_slug : chapitre inconnu « {slug} »")
            elif slug:
                errs.append(f"{oux}.chapitre_slug : sans objet quand chapitre_publie est faux")
    return errs


def structurer_emplacements(emp: dict) -> dict:
    """Regroupe les sections par classe (ordre d'apparition) et calcule les compteurs."""
    classes: list[dict] = []
    par_classe: dict[str, dict] = {}
    for section in emp["sections"]:
        code = section["classe"]
        if code not in par_classe:
            par_classe[code] = {
                "code": code,
                "libelle": section["classe_libelle"],
                "statut": section["classe_statut"],
                "matieres": [],
                "total": 0,
            }
            classes.append(par_classe[code])
        classe = par_classe[code]
        if section["classe_statut"] == "en_preparation":
            classe["statut"] = "en_preparation"
        n = len(section["emplacements"])
        classe["matieres"].append({
            "id": section["id"],
            "code": section["matiere"],
            "libelle": section["matiere_libelle"],
            "total": n,
            "emplacements": section["emplacements"],
        })
        classe["total"] += n
    par_matiere = {"Ma": 0, "Sc": 0}
    for section in emp["sections"]:
        par_matiere[section["matiere"]] = par_matiere.get(section["matiere"], 0) + len(section["emplacements"])
    total = sum(c["total"] for c in classes)
    return {
        **emp,
        "classes": classes,
        "total": total,
        "nb_classes": len(classes),
        "nb_sections": len(emp["sections"]),
        "par_matiere": par_matiere,
        "nb_en_preparation": sum(1 for c in classes if c["statut"] == "en_preparation"),
    }


def html_carte_avenir(x: dict) -> str:
    """Carte inactive « Espace réservé » : aucun lien vers une simulation inexistante."""
    titre_id = "avenir-titre-" + x["id"]
    matiere_badge = badge_matiere(x["matiere"], {"Ma": "Maths", "Sc": "Sciences"}.get(x["matiere"], x["matiere"]))
    capacites = "".join(f"<li>{e(c)}</li>" for c in x["capacites"])
    connaissances = "".join(f"<li>{e(c)}</li>" for c in x["connaissances"])
    modules = ", ".join(x["modules_bo"])
    lien = ""
    if x.get("chapitre_publie") and x.get("chapitre_slug"):
        lien = (
            f'<p class="avenir-carte__lien"><a class="lien-fleche" href="chapitres/{e(x["chapitre_slug"])}.html">'
            f'Voir le chapitre {e(x["chapitre"])}{icone("fleche")}</a></p>'
        )
    return f'''<article class="avenir-carte" data-classe="{e(x["classe"])}" data-matiere="{e(x["matiere"])}" aria-labelledby="{e(titre_id)}">
  <div class="avenir-carte__entete">
    <span class="badge badge--reserve">Espace réservé<span class="sr-only"> : simulation non encore publiée, non jouable</span></span>
    {matiere_badge}
  </div>
  <h4 class="avenir-carte__titre" id="{e(titre_id)}">{e(x["titre"])}</h4>
  <p class="avenir-carte__meta"><span>Chapitre : <strong>{e(x["chapitre"])}</strong></span><span aria-hidden="true">·</span><span>Thème : {e(x["theme"])}</span></p>
  <p class="avenir-carte__objectif">{e(x["objectif"])}</p>
  {lien}
  <details class="avenir-carte__details">
    <summary>Capacités et connaissances<span class="avenir-carte__compte-details">{len(x["capacites"])} capacité{"s" if len(x["capacites"]) > 1 else ""} · {len(x["connaissances"])} connaissance{"s" if len(x["connaissances"]) > 1 else ""}</span></summary>
    <div class="avenir-carte__details-corps">
      <h5>Capacités</h5>
      <ul class="avenir-carte__liste">{capacites}</ul>
      <h5>Connaissances</h5>
      <ul class="avenir-carte__liste">{connaissances}</ul>
      <p class="avenir-carte__bo"><strong>Modules du programme :</strong> {e(modules)}</p>
    </div>
  </details>
</article>'''


def construire_avenir(ctx: dict, emp: dict) -> str:
    site = ctx["site"]
    total = emp["total"]
    classes = emp["classes"]
    par = emp["par_matiere"]

    # Sommaire des classes (ancres) — masqué par le filtre si une classe disparaît.
    lignes_sommaire = []
    for c in classes:
        prep = '<span class="avenir-sommaire__prep">en préparation</span>' if c["statut"] == "en_preparation" else ""
        lignes_sommaire.append(
            f'<a class="avenir-sommaire__lien" href="#classe-{e(c["code"].lower())}" data-classe="{e(c["code"])}">'
            f'<span class="avenir-sommaire__code">{e(c["code"])}</span>'
            f'<span class="avenir-sommaire__nom">{e(c["libelle"])}</span>'
            f'<strong data-compte-sommaire data-total="{c["total"]}">{c["total"]}</strong>{prep}</a>'
        )
    sommaire = "".join(lignes_sommaire)

    # Blocs par classe puis par matière.
    blocs = []
    for i, c in enumerate(classes):
        prep = c["statut"] == "en_preparation"
        badge_prep = '<span class="badge badge--prepa">En préparation</span>' if prep else ""
        note_prep = (
            '<p class="avenir-classe__prepa">Classe en préparation : les emplacements et leurs rattachements sont indicatifs et peuvent évoluer.</p>'
            if prep else ""
        )
        matieres_html = []
        for s in c["matieres"]:
            cartes = "".join(html_carte_avenir(x) for x in s["emplacements"])
            matieres_html.append(f'''<div class="avenir-matiere" id="avenir-{e(s["id"])}" data-matiere="{e(s["code"])}">
  <header class="avenir-matiere__entete">
    <h3 class="avenir-matiere__titre" id="avenir-titre-{e(s["id"])}">{e(s["libelle"])}</h3>
    <p class="avenir-matiere__compte">{s["total"]} espace{"s" if s["total"] > 1 else ""} réservé{"s" if s["total"] > 1 else ""}</p>
  </header>
  <div class="grille avenir-grille">{cartes}</div>
</div>''')
        blocs.append(f'''<section class="avenir-classe" id="classe-{e(c["code"].lower())}" data-classe="{e(c["code"])}" aria-labelledby="avenir-titre-classe-{e(c["code"].lower())}">
  <header class="avenir-classe__entete">
    <span class="avenir-classe__index" aria-hidden="true">{i + 1:02d}</span>
    <div class="avenir-classe__texte">
      <h2 class="avenir-classe__titre" id="avenir-titre-classe-{e(c["code"].lower())}">{e(c["libelle"])}</h2>
      <p class="avenir-classe__meta"><span class="avenir-classe__code">{e(c["code"])}</span><span aria-hidden="true">·</span><span data-compte-classe data-total="{c["total"]}">{c["total"]} espace{"s" if c["total"] > 1 else ""} réservé{"s" if c["total"] > 1 else ""}</span><span aria-hidden="true">·</span><span>{len(c["matieres"])} matière{"s" if len(c["matieres"]) > 1 else ""}</span></p>
    </div>
    {badge_prep}
  </header>
  {note_prep}
  {"".join(matieres_html)}
</section>''')

    # Filtres par matière.
    boutons = [
        f'<button type="button" class="filtre" data-filtre="matiere" data-valeur="" aria-pressed="true">Toutes <span class="filtre__compte" aria-hidden="true">{total}</span></button>'
    ]
    for code, libelle in (("Ma", "Mathématiques"), ("Sc", "Sciences")):
        n = par.get(code, 0)
        if not n:
            continue
        boutons.append(
            f'<button type="button" class="filtre filtre--{code.lower()}" data-filtre="matiere" data-valeur="{code}" aria-pressed="false">'
            f'<span class="filtre__puce" aria-hidden="true"></span>{e(libelle)} <span class="filtre__compte" aria-hidden="true">{n}</span></button>'
        )
    prep_libelles = ", ".join(c["libelle"] for c in classes if c["statut"] == "en_preparation")

    meta_chips = [
        f'<li><strong>{total}</strong> espace{"s" if total > 1 else ""} réservé{"s" if total > 1 else ""}</li>',
        f'<li><strong>{emp["nb_classes"]}</strong> classe{"s" if emp["nb_classes"] > 1 else ""}</li>',
        f'<li><strong>{par.get("Ma", 0)}</strong> en mathématiques</li>',
        f'<li><strong>{par.get("Sc", 0)}</strong> en sciences</li>',
    ]
    if emp["nb_en_preparation"]:
        meta_chips.append(f'<li><strong>{emp["nb_en_preparation"]}</strong> classe{"s" if emp["nb_en_preparation"] > 1 else ""} en préparation</li>')

    hero = f'''<section class="hero-avenir" aria-labelledby="titre-avenir">
  <div class="conteneur">
    <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Hors parcours · Inventaire</p>
    <h1 class="hero-avenir__titre" id="titre-avenir">{e(emp["titre"])}</h1>
    <p class="hero-avenir__intro">{e(emp["intro"])}</p>
    <ul class="hero-ressources__meta avenir-meta" aria-label="En chiffres">{"".join(meta_chips)}</ul>
    <nav class="avenir-sommaire" aria-label="Aller aux classes">{sommaire}</nav>
  </div>
</section>
<div class="avenir-note-enveloppe">
  <div class="conteneur">
    <aside class="guide__note avenir-note" aria-label="À savoir">
      <span class="guide__note-icone" aria-hidden="true">{icone("horloge", "ico ico--grand")}</span>
      <div>
        <p class="guide__note-titre">À savoir</p>
        <p>{e(emp["note"])}</p>
        <p class="avenir-note__date">Inventaire établi le <time datetime="{e(emp["genere_le"])}">{e(date_fr(emp["genere_le"]))}</time>.</p>
      </div>
    </aside>
  </div>
</div>'''

    catalogue = f'''<section class="avenir-catalogue" aria-label="Emplacements réservés">
  <div class="conteneur">
    <div class="outils avenir-outils" id="avenir-filtres">
      <div class="outils__ligne">
        <div class="filtre-groupe" role="group" aria-labelledby="avenir-etiquette-matiere">
          <span class="filtre-groupe__etiquette" id="avenir-etiquette-matiere">Matière</span>
          <div class="filtre-groupe__boutons">{"".join(boutons)}</div>
        </div>
        <p class="avenir-compteur" role="status" aria-live="polite"><strong id="avenir-compteur-nb">{total}</strong> <span id="avenir-compteur-texte">espace{"s" if total > 1 else ""} réservé{"s" if total > 1 else ""} affiché{"s" if total > 1 else ""}</span></p>
      </div>
    </div>
    <p class="avenir-avertissement">Toutes les cartes de cette page sont inactives : aucune simulation n'est encore publiée pour ces emplacements. Elles ne sont donc pas jouables et ne contiennent aucun lien vers une simulation.</p>
    <noscript><p class="note-noscript">Le filtre par matière nécessite JavaScript ; les {total} emplacements sont tous affichés ci-dessous.</p></noscript>
    <div id="avenir-liste">{"".join(blocs)}</div>
    <div class="vide avenir-vide" id="avenir-vide" hidden>
      <p class="vide__dessin" aria-hidden="true">?</p>
      <h2 class="vide__titre">Aucun espace réservé</h2>
      <p class="vide__texte">Aucun emplacement ne correspond à ce filtre.</p>
      <button type="button" class="btn btn--principal" id="avenir-reinitialiser-vide">Afficher toutes les matières</button>
    </div>
  </div>
</section>'''

    contenu = hero + "\n" + catalogue

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": emp["titre"],
        "description": emp["intro"],
        "url": url_absolue(ctx, "simulations-a-venir.html"),
        "inLanguage": "fr",
        "dateModified": emp["genere_le"],
        "isPartOf": {"@type": "WebSite", "name": site["nom"], "url": ctx["url_base"]},
        "mainEntity": {
            "@type": "ItemList",
            "name": f"{total} espaces réservés",
            "numberOfItems": total,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": pos,
                    "name": x["titre"],
                    "description": x["objectif"],
                }
                for pos, x in enumerate(
                    [x for c in classes for s in c["matieres"] for x in s["emplacements"]], start=1
                )
            ],
        },
    }
    titre_page = f"{emp['titre']} · {site['nom']}"
    description = (
        f"{total} espaces réservés aux simulations en préparation, par classe et par matière : "
        "objectifs, capacités et connaissances. Emplacements inactifs, non jouables ; aucune date de publication annoncée."
    )
    return coquille(ctx, "simulations-a-venir.html", page="avenir", titre_page=titre_page,
                    description=description, contenu=contenu, jsonld=jsonld,
                    css=["assets/avenir.css"], scripts=["assets/avenir.js"])


def construire_teaser_avenir(ctx: dict, emp: dict) -> str:
    total = emp["total"]
    prep = ""
    if emp["nb_en_preparation"]:
        prep = " La 1re Bac Pro est en préparation."
    return f'''<section class="teaser-avenir" id="a-venir" aria-labelledby="titre-teaser-avenir">
  <div class="conteneur">
    <div class="teaser-avenir__carte">
      <div class="teaser-avenir__texte">
        <p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Hors parcours</p>
        <h2 class="section__titre" id="titre-teaser-avenir">Simulations <em>à venir</em></h2>
        <p class="section__intro">{e(f"{total} espaces réservés dans {emp['nb_classes']} classes, pour les mathématiques et les sciences : les emplacements des simulations qui ne sont pas encore publiées.{prep}")} Ils ne sont pas encore jouables ; aucune date de publication n'est annoncée.</p>
        <p class="teaser-avenir__actions"><a class="btn btn--principal btn--grand" href="simulations-a-venir.html">Voir les simulations à venir{icone("fleche")}</a><span class="teaser-avenir__mention">Emplacements inactifs, non jouables.</span></p>
      </div>
      <div class="teaser-avenir__chiffre" aria-hidden="true">
        <strong>{total}</strong>
        <span>espaces réservés</span>
        <small>{emp["nb_classes"]} classes · {emp["nb_sections"]} sections</small>
      </div>
    </div>
  </div>
</section>'''


def executer_build(args) -> int:
    date_iso = args.date
    if date_iso:
        if not RE_DATE.match(date_iso):
            raise ErreurBuild(f"--date : format AAAA-MM-JJ attendu (reçu : {date_iso!r})")
        try:
            dt.date.fromisoformat(date_iso)
        except ValueError:
            raise ErreurBuild(f"--date : date invalide ({date_iso!r})")
    else:
        date_iso = dt.date.today().isoformat()

    source_dir = Path(args.source).expanduser().resolve() if args.source else SOURCE_DEFAUT
    lycee_root = Path(args.lycee_root).expanduser().resolve() if args.lycee_root else LYCEE_DEFAUT
    chemin_catalogue = Path(args.catalogue).expanduser().resolve() if args.catalogue else CHEMIN_CATALOGUE
    chemin_parcours = Path(args.parcours).expanduser().resolve() if args.parcours else CHEMIN_PARCOURS
    chemin_ressources = Path(args.ressources).expanduser().resolve() if args.ressources else CHEMIN_RESSOURCES
    dossier_diags = Path(args.diagnostics_dir).expanduser().resolve() if args.diagnostics_dir else DOSSIER_DIAGNOSTICS

    cat = charger_json(chemin_catalogue, "outils/catalogue.json")
    errs, warns = valider_catalogue(cat)
    for w in warns:
        avertir(w)
    if errs:
        raise ErreurBuild("Erreurs dans le catalogue :\n  - " + "\n  - ".join(errs))

    if not source_dir.is_dir():
        raise ErreurBuild(f"Dossier source introuvable : {source_dir}")
    fichiers_racine = sorted(
        p.name for p in source_dir.iterdir() if p.is_file() and p.suffix.lower() == ".html"
    )
    if args.sync_marques:
        modifie, w = synchroniser_marques(cat, source_dir, fichiers_racine)
        for x in w:
            avertir(x)
        if modifie:
            ecrire_json(chemin_catalogue, cat)
            print(f"Marques synchronisées dans {afficher_chemin(chemin_catalogue)}.")
        else:
            print("Marques déjà à jour.")

    sims = resoudre_simulations(cat, source_dir, lycee_root)
    diags = charger_diagnostics(dossier_diags, {s["id"] for s in sims}, {n["code"] for n in cat["niveaux"]})
    parcours_brut = charger_json(chemin_parcours, "outils/parcours.json")
    parcours = charger_parcours(parcours_brut, sims, diags, cat)
    classes, matieres, chapitres = parcours["classes"], parcours["matieres"], parcours["chapitres"]
    emplacements_bruts = charger_json(CHEMIN_EMPLACEMENTS, "outils/emplacements.json")
    errs_emp = valider_emplacements(emplacements_bruts, {ch["id"] for ch in chapitres})
    if errs_emp:
        raise ErreurBuild("Erreurs dans outils/emplacements.json :\n  - " + "\n  - ".join(errs_emp))
    emplacements = structurer_emplacements(emplacements_bruts)
    ressources_brutes = charger_json(chemin_ressources, "outils/ressources.json")
    rs = resoudre_ressources(ressources_brutes, lycee_root)
    ctx = construire_contexte(cat["site"], date_iso)
    ctx["nav_ressources"] = rs["page"]["navigation"]
    donnees = {
        "classes": classes,
        "matieres": matieres,
        "chapitres": chapitres,
        "diagnostics": diags,
        "sims": sims,
        "cat_niveaux": cat["niveaux"],
        "cat_livrables": cat["livrables"],
        "ressources": rs,
        "emplacements": emplacements,
    }

    # --- Copie des simulations, des ressources et de l'application
    supprimes_sims = copier_simulations(sims)
    supprimes_ressources = copier_ressources(rs["records"])
    etat_app, msg_app = copier_app_analyse(lycee_root)

    # --- Pages
    pages: dict[str, str] = {}
    pages["index.html"] = construire_accueil(ctx, donnees)
    pages["activites.html"] = construire_activites(ctx, donnees)
    pages["ressources.html"] = construire_ressources(ctx, rs)
    pages["simulations-a-venir.html"] = construire_avenir(ctx, emplacements)
    for ch in chapitres:
        pages[ch["href"]] = construire_chapitre(ctx, ch)
    for d in diags:
        pages[d["_href"]] = construire_diagnostic(ctx, d, donnees)
    for chemin, contenu in pages.items():
        ecrire_texte(RACINE / chemin, contenu)
    supprimes_chapitres = nettoyer_pages(RACINE / "chapitres", {ch["id"] + ".html" for ch in chapitres})
    supprimes_diags = nettoyer_pages(RACINE / "diagnostics", {d["slug"] + ".html" for d in diags})

    # --- Manifestes
    data_simulations = {
        "version": 1,
        "genere_le": date_iso,
        "site": copy_site(cat["site"]),
        "niveaux": cat["niveaux"],
        "matieres": cat["matieres"],
        "livrables": cat["livrables"],
        "total": {"simulations": len(sims), "octets": sum(s["octets"] for s in sims)},
        "simulations": [sim_public(s) for s in sims],
    }
    data_parcours = {
        "version": 1,
        "genere_le": date_iso,
        "classes": classes,
        "matieres": matieres,
        "diagnostics": [diagnostic_public(d) for d in diags],
        "chapitres": [chapitre_public(ch) for ch in chapitres],
    }
    data_ressources = {
        "version": 1,
        "genere_le": date_iso,
        "page": rs["page"],
        "groupes": rs["groupes"],
        "total": rs["total"],
        "ressources": [ressource_publique(r) for r in rs["records"]],
    }
    data_emplacements = {
        "version": 1,
        "genere_le": date_iso,
        "source": "outils/emplacements.json",
        "titre": emplacements["titre"],
        "intro": emplacements["intro"],
        "note": emplacements["note"],
        "total": emplacements["total"],
        "classes": [
            {
                "code": c["code"],
                "libelle": c["libelle"],
                "statut": c["statut"],
                "total": c["total"],
                "matieres": [
                    {
                        "id": s["id"],
                        "code": s["code"],
                        "libelle": s["libelle"],
                        "total": s["total"],
                        "emplacements": s["emplacements"],
                    }
                    for s in c["matieres"]
                ],
            }
            for c in emplacements["classes"]
        ],
    }
    ecrire_json(DOSSIER_DATA / "simulations.json", data_simulations)
    ecrire_json(DOSSIER_DATA / "parcours.json", data_parcours)
    ecrire_json(DOSSIER_DATA / "ressources.json", data_ressources)
    ecrire_json(DOSSIER_DATA / "emplacements.json", data_emplacements)

    # --- Récapitulatif
    total_octets = sum(s["octets"] for s in sims)
    nb_vignettes = sum(1 for s in sims if s["vignette"])
    nb_favoris = sum(1 for s in sims if s["favori"])
    print(f"Build terminé — {date_iso}")
    print(f"  {len(sims)} simulations ({total_octets} octets, {nb_vignettes} vignette(s), {nb_favoris} favori(s))")
    print(f"  {len(chapitres)} chapitres, {sum(len(ch['niveaux']) for ch in chapitres)} niveaux, {len(diags)} diagnostics, {len(classes)} classes")
    nb_vignettes_rs = sum(1 for r in rs["records"] if r["vignette"])
    print(f"  {len(rs['records'])} ressources générales ({rs['total']['octets']} octets, {nb_vignettes_rs} vignette(s), {sum(1 for r in rs['records'] if r['remplacements'])} fichier(s) avec remplacement, {rs['nb_polices']} avec polices Google optionnelles)")
    print(f"  pages : index.html, activites.html, ressources.html, simulations-a-venir.html, {len(chapitres)} page(s) chapitre, {len(diags)} page(s) diagnostic")
    print(f"  simulations à venir : {emplacements['total']} emplacements réservés, {emplacements['nb_classes']} classes, {emplacements['nb_sections']} sections, {emplacements['nb_en_preparation']} classe(s) en préparation")
    print(f"  application Analyse_Evaluations : {msg_app}")
    if supprimes_sims:
        print(f"  simulations obsolètes supprimées : {', '.join(supprimes_sims)}")
    if supprimes_chapitres:
        print(f"  pages chapitre obsolètes supprimées : {', '.join(supprimes_chapitres)}")
    if supprimes_diags:
        print(f"  pages diagnostic obsolètes supprimées : {', '.join(supprimes_diags)}")
    if supprimes_ressources:
        print(f"  ressources obsolètes supprimées : {', '.join(supprimes_ressources)}")
    print(f"  données : {afficher_chemin(DOSSIER_DATA / 'simulations.json')}, {afficher_chemin(DOSSIER_DATA / 'parcours.json')}, {afficher_chemin(DOSSIER_DATA / 'ressources.json')}, {afficher_chemin(DOSSIER_DATA / 'emplacements.json')}")
    return 0


def copy_site(site: dict) -> dict:
    return {cle: site[cle] for cle in site}


def parser_arguments(argv=None):
    parser = argparse.ArgumentParser(
        prog="build_site.py",
        description="Génère le site Parcours (GitHub Pages) : pages, simulations, manifestes.",
        epilog="Sans option, le build lit outils/catalogue.json, outils/parcours.json et outils/diagnostics/*.json "
               "à la racine du dépôt et les sources dans PUBLICATION_GITHUB et la racine LycéePro.",
    )
    parser.add_argument("--source", default=None, metavar="DOSSIER",
                        help=f"dossier des simulations sans champ source (défaut : {SOURCE_DEFAUT})")
    parser.add_argument("--lycee-root", default=None, metavar="RACINE",
                        help=f"racine LycéePro 2026-2027 pour résoudre catalogue.source et WebApp (défaut : {LYCEE_DEFAUT})")
    parser.add_argument("--date", default=None, metavar="AAAA-MM-JJ",
                        help="date de génération (défaut : aujourd'hui)")
    parser.add_argument("--sync-marques", action="store_true",
                        help="relit marques.txt et favoris.txt de la source et met à jour marque dans catalogue.json")
    parser.add_argument("--catalogue", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--parcours", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--diagnostics-dir", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--ressources", default=None, help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parser_arguments(argv)
    try:
        return executer_build(args)
    except ErreurBuild as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrompu.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
