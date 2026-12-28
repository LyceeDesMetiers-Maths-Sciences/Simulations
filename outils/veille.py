#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Veille des versions de simulations (lecture seule).

Compare les sources retenues par outils/catalogue.json aux autres fichiers HTML
présents dans l'arbre LycéePro, et recense les HTML hors sélection.

Usage :
  python3 outils/veille.py [--lycee-root RACINE] [--source DOSSIER]
                           [--out tests/veille.md] [--json tests/veille.json]

Ne publie rien automatiquement : produit un rapport pour l'enseignant/le lead.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE_DEFAUT = "/home/jeanpat/Documents/LycéePro/2026-2027"
SOURCE_DEFAUT = os.path.join(RACINE_DEFAUT, "Simulations", "PUBLICATION_GITHUB")
TREES = ["_1CAP", "_2CAP", "_Première BP", "_Seconde BP", "_Terminale BP"]
DOSSIERS_EXCLUS = {"Archives", "Archives_Qwen", "TestCopie", "COPIES", "COPIES NUMERIQUES",
                   "__pycache__", "node_modules", ".git", "Prototypes"}
MOTIFS_EXCLUS = re.compile(r"(\.bak|DEBUG|superseded|correction|_old|brouillon)", re.I)
MOTIF_SIM = re.compile(r"(^|[/\\])(simulation|simulation reviewer|Simulation)([/\\]|$)", re.I)
LIVRABLES = {"sim", "eval", "cours", "tp", "ex", "fc", "exqcm"}
CLASSES = ("1CAP", "2CAP", "1BP", "2BP", "TermBP", "3PM")


def ascii_(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()


def tokens(s):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", ascii_(s))
    s = re.sub(r"[^A-Za-z0-9]+", " ", s).lower()
    return {w for w in s.split() if w}


def cle_sim(fichier):
    """(classe, tokens de séquence) depuis un nom canonique."""
    stem = re.sub(r"\.html?$", "", fichier, flags=re.I)
    parties = stem.split("_")
    classe = parties[0] if parties and parties[0] in CLASSES else ""
    # enlève classe, domaine, livrable et sujet facultatif : on prend le 3e segment (séquence)
    seq = parties[2] if len(parties) >= 3 else stem
    return classe, tokens(seq)


def mtime_iso(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def date_iso(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def dossier_sequence(chemin, racine):
    """Dossier de séquence = parent du dossier simulation / simulation reviewer."""
    rel = os.path.relpath(os.path.dirname(chemin), racine)
    parties = rel.split(os.sep)
    for i, p in enumerate(parties):
        if p.lower() in ("simulation", "simulation reviewer"):
            return os.sep.join(parties[:i])
    return None


def lister_html(racine):
    """HTML des arbres de classes dans les dossiers simulation/reviewer (Tmp inclus)."""
    out = []
    for tree in TREES:
        base = os.path.join(racine, tree)
        if not os.path.isdir(base):
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in DOSSIERS_EXCLUS and not d.startswith("Archives")]
            if not MOTIF_SIM.search(dp.replace(os.sep, "/")):
                continue
            for f in fns:
                if not f.lower().endswith((".html", ".htm")):
                    continue
                if MOTIFS_EXCLUS.search(f):
                    continue
                p = os.path.join(dp, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                out.append({
                    "chemin": p,
                    "rel": os.path.relpath(p, racine),
                    "fichier": f,
                    "dossier": os.path.dirname(p),
                    "seq": dossier_sequence(p, racine) or "",
                    "mtime": st.st_mtime,
                    "date": mtime_iso(st.st_mtime),
                    "octets": st.st_size,
                    "sha256": sha256(p),
                    "tmp": "Tmp" in os.path.relpath(p, racine).split(os.sep),
                    "reviewer": "reviewer" in os.path.relpath(p, racine).lower(),
                })
    return out


def charger_catalogue(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lycee-root", default=RACINE_DEFAUT)
    ap.add_argument("--source", default=SOURCE_DEFAUT)
    ap.add_argument("--catalogue", default=os.path.join(ICI, "catalogue.json"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(ICI), "tests", "veille.md"))
    ap.add_argument("--json", dest="json_out", default=os.path.join(os.path.dirname(ICI), "tests", "veille.json"))
    args = ap.parse_args()

    racine = os.path.abspath(args.lycee_root)
    source_dir = os.path.abspath(args.source)
    cat = charger_catalogue(args.catalogue)
    sims = cat.get("simulations", [])
    htmls = lister_html(racine)
    par_chemin = {os.path.abspath(h["chemin"]): h for h in htmls}

    # --- sources retenues ---
    infos = []
    for s in sims:
        fichier = s["fichier"]
        src_rel = s.get("source")
        if src_rel:
            src = src_rel if os.path.isabs(src_rel) else os.path.join(racine, src_rel)
            origine = "catalogue.source"
        else:
            src = os.path.join(source_dir, fichier)
            origine = "PUBLICATION_GITHUB"
        src = os.path.abspath(src)
        rootp = os.path.abspath(os.path.join(source_dir, fichier))
        classe, toks = cle_sim(fichier)
        info = {
            "fichier": fichier, "titre": s.get("titre", fichier), "version": s.get("version"),
            "classe": classe, "tokens": toks, "source": src, "source_rel": os.path.relpath(src, racine) if os.path.exists(src) else src_rel,
            "origine": origine, "source_existe": os.path.exists(src),
            "seq": dossier_sequence(src, racine) if os.path.exists(src) else None,
            "root_existe": os.path.exists(rootp),
            "root_mtime": os.stat(rootp).st_mtime if os.path.exists(rootp) else None,
            "root_date": date_iso(os.stat(rootp).st_mtime) if os.path.exists(rootp) else None,
            "root_sha": sha256(rootp) if os.path.exists(rootp) else None,
            "source_mtime": os.stat(src).st_mtime if os.path.exists(src) else None,
            "source_date": date_iso(os.stat(src).st_mtime) if os.path.exists(src) else None,
            "source_sha": sha256(src) if os.path.exists(src) else None,
            "source_tokens": tokens(os.path.basename(src)) if os.path.exists(src) else set(),
        }
        infos.append(info)

    # --- rattachement des candidats ---
    attribues = {}
    from collections import Counter
    for info in infos:
        cible = set()
        if info["seq"] is not None:
            for h in htmls:
                if h["seq"] == info["seq"]:
                    cible.add(os.path.abspath(h["chemin"]))
        # Source racine absente de l'arbre : jumeaux par empreinte, puis tokens de séquence.
        if info["seq"] is None:
            if info.get("root_sha"):
                jumeaux = [h for h in htmls if h["sha256"] == info["root_sha"]]
                if jumeaux:
                    info["seq"] = jumeaux[0]["seq"]
            if info["seq"] is None and info["tokens"]:
                bons = [h for h in htmls
                        if h["fichier"].split("_")[0] == info["classe"] and info["tokens"] <= tokens(h["fichier"])]
                if bons:
                    info["seq"] = Counter(h["seq"] for h in bons).most_common(1)[0][0]
            if info["seq"] is not None:
                for h in htmls:
                    if h["seq"] == info["seq"]:
                        cible.add(os.path.abspath(h["chemin"]))
        # Similaire : mêmes classe + tokens de séquence dans le nom
        for c in sorted(cible, key=lambda p: p):
            h = par_chemin.get(c)
            if h is None:
                continue
            ht = tokens(h["fichier"])
            c_classe = h["fichier"].split("_")[0]
            similaire = (c_classe == info["classe"] and info["tokens"] <= ht)
            # les autres fichiers de la même séquence (P2, éval, activité, etc.)
            attribues.setdefault(c, []).append({
                "sim": info["fichier"], "similaire": similaire,
                "choisi": c == os.path.abspath(info["source"]),
                "plus_recent": (info["source_mtime"] is not None and h["mtime"] > info["source_mtime"] + 1),
            })
        info["candidats"] = sorted(
            [par_chemin[c] for c in cible if c in par_chemin],
            key=lambda h: (-h["mtime"], h["rel"]),
        )
        info["plus_recents"] = [h for h in info["candidats"]
                                if info["source_mtime"] is not None and h["mtime"] > info["source_mtime"] + 1
                                and h["sha256"] != info["source_sha"]]
        info["source_dans_arbre"] = os.path.abspath(info["source"]) in par_chemin

    # --- autres HTML non rattachés ---
    autres = []
    for h in htmls:
        if os.path.abspath(h["chemin"]) in attribues:
            continue
        if h["mtime"] >= datetime.datetime(2026, 11, 1).timestamp():
            autres.append({**h, "categorie": "arbre de classes"})
    # CANDIDATES et BAD récents (hors arbres de classes)
    cand_dir = os.path.join(racine, "Simulations", "CANDIDATES Novembre 2026")
    if os.path.isdir(cand_dir):
        for f in sorted(os.listdir(cand_dir)):
            if f.lower().endswith((".html", ".htm")):
                p = os.path.join(cand_dir, f)
                st = os.stat(p)
                autres.append({"chemin": p, "rel": os.path.relpath(p, racine), "fichier": f,
                               "date": mtime_iso(st.st_mtime), "mtime": st.st_mtime, "octets": st.st_size,
                               "categorie": "CANDIDATES Novembre 2026"})
    bad_dir = os.path.join(racine, "Simulations", "BAD")
    if os.path.isdir(bad_dir):
        for f in sorted(os.listdir(bad_dir)):
            if not f.lower().endswith((".html", ".htm")):
                continue
            p = os.path.join(bad_dir, f)
            st = os.stat(p)
            if st.st_mtime >= datetime.datetime(2026, 12, 1).timestamp():
                autres.append({"chemin": p, "rel": os.path.relpath(p, racine), "fichier": f,
                               "date": mtime_iso(st.st_mtime), "mtime": st.st_mtime, "octets": st.st_size,
                               "categorie": "Simulations/BAD (récent)"})
    autres.sort(key=lambda x: (-x["mtime"], x["rel"]))

    # --- rapport ---
    lignes = []
    aj = lignes.append
    aj("# Rapport de veille — versions et autres HTML")
    aj("")
    aj(f"- Généré le : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    aj(f"- Racine LycéePro : {racine}")
    aj(f"- Source de publication : {source_dir}")
    aj(f"- Simulations du catalogue : {len(sims)}")
    aj("- Méthode : lecture seule ; dossiers simulation / simulation reviewer / Tmp (Archives, DEBUG, bak, superseded exclus).")
    aj("")
    aj("## 1. Sources retenues")
    aj("")
    aj("| Simulation | Source retenue | Date | Version | Statut |")
    aj("|---|---|---|---|---|")
    for i in infos:
        st = []
        if not i["source_existe"]:
            st.append("**SOURCE INTROUVABLE**")
        if i["origine"] == "catalogue.source":
            st.append("override catalogue")
            if i["root_existe"] and i["root_mtime"] > (i["source_mtime"] or 0) + 1:
                st.append("⚠ racine plus récente que la source retenue")
            else:
                st.append(f"racine PUBLICATION : {i['root_date']}")
        else:
            st.append("fichier racine")
        aj(f"| {i['titre']} ({i['fichier']}) | {i['source_rel']} | {i['source_date'] or '—'} | {i['version'] or '—'} | {' ; '.join(st)} |")
    aj("")
    aj("## 2. Fichiers plus récents que la source retenue")
    aj("")
    aucun = True
    for i in infos:
        if i["plus_recents"]:
            aucun = False
            aj(f"### {i['titre']} ({i['fichier']})")
            aj("")
            aj(f"Source retenue : {i['source_rel']} ({i['source_date']})")
            aj("")
            for h in i["plus_recents"]:
                aj(f"- **{h['rel']}** — {h['date']} — {h['octets']} o — {'brouillon Tmp' if h['tmp'] else 'arbre'} — sha {h['sha256'][:12]}")
            aj("")
    if aucun:
        aj("Aucun fichier plus récent que la source retenue n'a été trouvé dans les dossiers de simulation.")
        aj("")
    aj("## 3. Autres versions / fichiers de la même séquence (historique)")
    aj("")
    for i in infos:
        autres_seq = [h for h in i["candidats"] if os.path.abspath(h["chemin"]) != os.path.abspath(i["source"])]
        if not autres_seq:
            continue
        aj(f"### {i['titre']} ({i['fichier']}) — {len(autres_seq)} autre(s) fichier(s)")
        aj("")
        for h in autres_seq[:25]:
            tags = []
            if h["reviewer"]:
                tags.append("reviewer")
            if h["tmp"]:
                tags.append("Tmp")
            if any(a["sim"] == i["fichier"] and a["similaire"] for a in attribues.get(os.path.abspath(h["chemin"]), [])):
                tags.append("même séquence")
            aj(f"- {h['rel']} — {h['date']} — {h['octets']} o" + (f" [{', '.join(tags)}]" if tags else ""))
        if len(autres_seq) > 25:
            aj(f"- … et {len(autres_seq) - 25} autre(s) (voir JSON)")
        aj("")
    aj("## 4. Autres HTML non rattachés à la sélection")
    aj("")
    if not autres:
        aj("Aucun.")
    else:
        for h in autres:
            aj(f"- **{h['rel']}** — {h['date']} — {h['octets']} o — {h['categorie']}")
    aj("")
    aj("## 5. Recommandations")
    aj("")
    reco = []
    for i in infos:
        if i["plus_recents"]:
            noms = ", ".join(os.path.basename(h["chemin"]) for h in i["plus_recents"][:4])
            reco.append(f"- **{i['titre']}** : {len(i['plus_recents'])} fichier(s) plus récent(s) que la source retenue ({noms}) — à examiner avant publication.")
        if not i["source_existe"]:
            reco.append(f"- **{i['fichier']}** : source introuvable ({i['source_rel']}) — corriger le catalogue.")
        if i["origine"] == "catalogue.source" and i["root_existe"] and i["root_mtime"] > (i["source_mtime"] or 0) + 1:
            reco.append(f"- **{i['fichier']}** : le fichier racine PUBLICATION est plus récent que la source retenue — arbitrer.")
    if autres:
        reco.append(f"- {len(autres)} autre(s) HTML hors sélection recensé(s) (CANDIDATES, BAD récents, brouillons) — non publiés ; à valider par l'enseignant si besoin.")
    if not reco:
        reco.append("- Aucune alerte : les sources retenues sont les plus récentes trouvées et cohérentes.")
    lignes.extend(reco)
    aj("")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")

    data = {
        "genere_le": datetime.datetime.now().isoformat(timespec="seconds"),
        "racine": racine, "source": source_dir,
        "simulations": [{k: (sorted(v) if isinstance(v, set) else v) for k, v in i.items() if k not in ("candidats", "plus_recents")} | {
            "candidats": [{k: v for k, v in h.items() if k != "chemin"} for h in i["candidats"]],
            "plus_recents": [{k: v for k, v in h.items() if k != "chemin"} for h in i["plus_recents"]],
        } for i in infos],
        "autres_html": [{k: v for k, v in h.items() if k != "chemin"} for h in autres],
    }
    with open(args.json_out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    alertes = sum(1 for i in infos if i["plus_recents"]) + (1 if autres else 0)
    print(f"Veille : {len(infos)} simulations, {sum(1 for i in infos if i['plus_recents'])} avec fichier(s) plus récent(s), {len(autres)} autre(s) HTML.")
    print(f"Rapport : {args.out}")
    print(f"JSON    : {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
