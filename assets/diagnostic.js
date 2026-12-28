/* ==========================================================================
   Parcours — Maths & Sciences · diagnostic.js
   Runtime des diagnostics de prérequis : accueil, test une question à la fois,
   bilan par compétence, export copie-sim/1 (+ clé .txt) compatible avec
   l'application Analyse_Evaluations. Aucun réseau, aucun stockage serveur.
   ========================================================================== */
(function () {
  "use strict";

  var source = document.getElementById("donnees-diagnostic");
  if (!source) return;
  var donnees;
  try {
    donnees = JSON.parse(source.textContent || "");
  } catch (err) {
    return;
  }

  var ecranAccueil = document.getElementById("ecran-accueil");
  var zone = document.getElementById("zone-diagnostic");
  var formDemarrage = document.getElementById("form-demarrage");
  var champEleve = document.getElementById("eleve");
  var champClasse = document.getElementById("classe");
  var noteContexte = document.getElementById("contexte-chapitre");
  if (!ecranAccueil || !zone || !formDemarrage) return;

  var questions = Array.isArray(donnees.questions) ? donnees.questions : [];
  var total = questions.length;
  var seuils = Array.isArray(donnees.seuils) ? donnees.seuils.slice().sort(function (a, b) { return a.min - b.min; }) : [];
  var competenceParId = {};
  (donnees.competences || []).forEach(function (c) { competenceParId[c.id] = c; });
  var classesParCode = {};
  (donnees.classes || []).forEach(function (c) { classesParCode[c.code] = c; });
  var chapitresParId = {};
  (donnees.chapitres || []).forEach(function (c) { chapitresParId[c.id] = c; });
  var aliasClasse = {};
  (donnees.classes || []).forEach(function (c) {
    aliasClasse[normaliserTexte(c.code)] = c.code;
    aliasClasse[normaliserTexte(c.court)] = c.code;
    aliasClasse[normaliserTexte(c.libelle)] = c.code;
  });

  var MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  var LETTRES = ["A", "B", "C", "D", "E", "F"];
  var TYPES_LIBELLES = { qcm: "QCM", numerique: "Réponse numérique", vrai_faux: "Vrai ou faux", texte: "Réponse courte" };

  var etat = {
    ecran: "accueil",
    eleve: "",
    classe: "",
    chapitre: null,
    index: 0,
    reponses: [],
    durees: [],
    debutQuestion: 0,
    resultat: null
  };

  /* ---------- Utilitaires ---------- */

  function esc(valeur) {
    return String(valeur == null ? "" : valeur)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function pluriel(n, singulier, pluriel_) {
    return n <= 1 ? singulier : (pluriel_ || singulier + "s");
  }

  function arrondi1(x) {
    return Math.round(x * 10) / 10;
  }

  function pourcentTexte(x) {
    var v = arrondi1(x);
    return (Math.round(v) === v ? String(v) : String(v).replace(".", ",")) + " %";
  }

  function normaliserTexte(texte) {
    var s = String(texte == null ? "" : texte).toLowerCase();
    s = s.replace(/œ/g, "oe").replace(/æ/g, "ae").replace(/[\u2019\u2018\u0060\u00b4]/g, "'");
    if (typeof s.normalize === "function") s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    return s.replace(/\s+/g, " ").trim();
  }

  function analyserNombre(texte) {
    var s = String(texte == null ? "" : texte)
      .replace(/[\s\u00a0\u202f]/g, "")
      .replace(/[\u2212\u2013\u2014]/g, "-")
      .replace(",", ".");
    if (!s) return null;
    if (/^[+-]?(\d+(\.\d*)?|\.\d+)$/.test(s)) return Number(s);
    var m = /^[+-]?(\d+(\.\d*)?|\.\d+)/.exec(s);
    return m ? Number(m[0]) : null;
  }

  function hashStr(s) {
    var h = 5381;
    s = String(s);
    for (var i = 0; i < s.length; i++) {
      h = ((h << 5) + h + s.charCodeAt(i)) >>> 0;
    }
    return ("00000000" + h.toString(16)).slice(-8);
  }

  function dateLongue(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
    if (!m) return String(iso || "");
    var jour = parseInt(m[3], 10);
    return (jour === 1 ? "1er" : String(jour)) + " " + MOIS[parseInt(m[2], 10) - 1] + " " + m[1];
  }

  function dureeLisible(secondes) {
    secondes = Math.max(0, Math.round(secondes));
    if (secondes < 60) return secondes + " s";
    var m = Math.floor(secondes / 60);
    var s = secondes % 60;
    return m + " min " + (s < 10 ? "0" : "") + s + " s";
  }

  function maintenant() {
    return (window.performance && typeof window.performance.now === "function") ? window.performance.now() : Date.now();
  }

  function niveauPour(pct) {
    var choisi = { index: 0, code: seuils.length ? seuils[0].code : "—", libelle: seuils.length ? seuils[0].libelle : "" };
    for (var i = 0; i < seuils.length; i++) {
      if (pct + 1e-9 >= seuils[i].min) {
        choisi = { index: i, code: seuils[i].code, libelle: seuils[i].libelle };
      }
    }
    return choisi;
  }

  function classeJauge(index) {
    return "jauge-c" + Math.max(0, Math.min(5, index));
  }

  function nettoyerFichier(texte, defaut) {
    var s = String(texte == null ? "" : texte).toLowerCase();
    if (typeof s.normalize === "function") s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    s = s.replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    if (s.length > 48) s = s.slice(0, 48).replace(/-+$/g, "");
    return s || defaut;
  }

  function telecharger(nom, contenu, typeMime) {
    try {
      var blob = new Blob([contenu], { type: typeMime || "application/json;charset=utf-8" });
      if (window.navigator && window.navigator.msSaveBlob) {
        window.navigator.msSaveBlob(blob, nom);
        return true;
      }
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = nom;
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) { /* ignore */ } }, 1500);
      return true;
    } catch (e) {
      return false;
    }
  }

  function lireURL() {
    var params;
    try { params = new URLSearchParams(window.location.search); } catch (e) { return; }
    var codeClasse = params.get("classe") || "";
    var idChapitre = params.get("chapitre") || "";
    var chapitre = chapitresParId[idChapitre] || null;
    if (chapitre) {
      etat.chapitre = chapitre;
      if (noteContexte) {
        noteContexte.hidden = false;
        noteContexte.innerHTML = "Vous arrivez depuis le chapitre <a href=\"" + esc(chapitre.href) + "\">" + esc(chapitre.titre) + "</a> (" + esc(chapitre.classe_court) + " · " + esc(chapitre.matiere_libelle) + ").";
      }
      if (!codeClasse) codeClasse = chapitre.classe;
    }
    if (classesParCode[codeClasse]) {
      etat.classe = codeClasse;
      if (champClasse) champClasse.value = codeClasse;
    }
  }

  /* ---------- Évaluation des réponses ---------- */

  function choixDe(q) {
    if (q.type === "qcm") return q.choix.slice();
    if (q.type === "vrai_faux") return ["Vrai", "Faux"];
    return [];
  }

  function valeurReponse(q, brut) {
    if (q.type === "qcm") {
      if (brut === null || brut === undefined || brut === "") {
        return { reponse: "", affichage: "", correct: false, bonne: q.choix[q.reponse], bonneAffichage: q.choix[q.reponse] };
      }
      var texte = q.choix[brut];
      return { reponse: texte, affichage: texte, correct: brut === q.reponse, bonne: q.choix[q.reponse], bonneAffichage: q.choix[q.reponse] };
    }
    if (q.type === "vrai_faux") {
      if (brut === null || brut === undefined) {
        return { reponse: "", affichage: "", correct: false, bonne: q.reponse ? "Vrai" : "Faux", bonneAffichage: q.reponse ? "Vrai" : "Faux" };
      }
      var t = brut ? "Vrai" : "Faux";
      return { reponse: t, affichage: t, correct: brut === q.reponse, bonne: q.reponse ? "Vrai" : "Faux", bonneAffichage: q.reponse ? "Vrai" : "Faux" };
    }
    if (q.type === "numerique") {
      var brutTxt = String(brut == null ? "" : brut).trim();
      var val = analyserNombre(brutTxt);
      var tol = (typeof q.tolerance === "number" ? q.tolerance : 0);
      var ok = val !== null && Math.abs(val - q.reponse) <= tol + 1e-9;
      var unite = q.unite ? " " + q.unite : "";
      return {
        reponse: brutTxt,
        affichage: brutTxt === "" ? "" : brutTxt + unite,
        correct: ok,
        bonne: String(q.reponse),
        bonneAffichage: String(q.reponse) + unite
      };
    }
    var rep = String(brut == null ? "" : brut).trim();
    var normalizee = normaliserTexte(rep);
    var acceptees = (q.reponses || []).map(normaliserTexte);
    var correct = rep !== "" && acceptees.indexOf(normalizee) !== -1;
    return {
      reponse: rep,
      affichage: rep,
      correct: correct,
      bonne: (q.reponses || [])[0] || "",
      bonneAffichage: (q.reponses || [])[0] || ""
    };
  }

  function calculerResultat() {
    var maintenantDate = new Date();
    var horodatage = maintenantDate.toISOString();
    var eleve = etat.eleve;
    var classe = etat.classe;
    var questionsExport = [];
    var score = 0;
    var dureesMs = 0;

    for (var i = 0; i < total; i++) {
      var q = questions[i];
      var comp = competenceParId[q.competence] || { id: q.competence, libelle: q.competence };
      var evalQ = valeurReponse(q, etat.reponses[i]);
      if (evalQ.correct) score++;
      var dureeMs = etat.durees[i] || 0;
      dureesMs += dureeMs;
      var choix = choixDe(q);
      var hash = hashStr(q.enonce + choix.join("") + evalQ.bonne);
      var hashReponse = hashStr(hash + "|" + evalQ.reponse + "|" + (evalQ.correct ? "1" : "0"));
      questionsExport.push({
        n: i + 1,
        etape: comp.libelle,
        enonce: q.enonce,
        choix: choix,
        reponse_choisie: evalQ.reponse,
        bonne_reponse: evalQ.bonne,
        correct: evalQ.correct,
        points: evalQ.correct ? 1 : 0,
        bareme: 1,
        hash: hash,
        hash_reponse: hashReponse,
        duree_s: Math.round(dureeMs / 100) / 10,
        type: q.type,
        competence: q.competence
      });
    }

    var cleHash = hashStr(questionsExport.map(function (x) { return x.hash; }).join("") + eleve + classe + horodatage);
    var cleReponses = hashStr(questionsExport.map(function (x) { return x.hash_reponse; }).join("") + eleve + classe + horodatage);
    var pctGlobal = total ? (score / total) * 100 : 0;
    var niveauGlobal = niveauPour(pctGlobal);

    var profil = [];
    (donnees.competences || []).forEach(function (comp) {
      var dedans = [];
      questionsExport.forEach(function (x) { if (x.competence === comp.id) dedans.push(x); });
      if (!dedans.length) return;
      var points = dedans.reduce(function (a, x) { return a + x.points; }, 0);
      var bareme = dedans.reduce(function (a, x) { return a + x.bareme; }, 0);
      var pct = bareme ? (points / bareme) * 100 : 0;
      var niveau = niveauPour(pct);
      profil.push({
        competence: comp.id,
        libelle: comp.libelle,
        score: points,
        total: bareme,
        pct: arrondi1(pct),
        niveau: niveau.code
      });
    });

    var dureeTotale = Math.round(dureesMs / 1000);
    var chapitre = donnees.classe_export || donnees.titre;
    var copie = {
      schema: "copie-sim/1",
      chapitre: chapitre,
      eleve: eleve,
      classe: classe,
      niveau: 1,
      horodatage: horodatage,
      date: horodatage.slice(0, 10),
      duree_totale_s: dureeTotale,
      score: score,
      total: total,
      bareme: total,
      sorties_onglet: 0,
      infractions: 0,
      statut: "ok",
      cle_hash: cleHash,
      cle_reponses: cleReponses,
      questions: questionsExport,
      profil: profil
    };

    var evaluations = questions.map(function (q, i) {
      var ev = valeurReponse(q, etat.reponses[i]);
      return {
        reponse: ev.reponse,
        affichage: ev.affichage,
        correct: ev.correct,
        bonne: ev.bonne,
        bonneAffichage: ev.bonneAffichage
      };
    });

    return {
      copie: copie,
      horodatage: horodatage,
      date: horodatage.slice(0, 10),
      dureeTotale: dureeTotale,
      dureeMs: dureesMs,
      score: score,
      total: total,
      pct: pctGlobal,
      niveau: niveauGlobal,
      profil: profil,
      evaluations: evaluations
    };
  }

  /* ---------- Navigation entre les écrans ---------- */

  function majModeEcran() {
    var conteneur = document.querySelector(".conteneur--diag");
    if (conteneur) conteneur.classList.toggle("diag-en-cours", etat.ecran !== "accueil");
  }

  function demarrer() {
    etat.reponses = new Array(total).fill(null);
    etat.durees = new Array(total).fill(0);
    etat.index = 0;
    etat.resultat = null;
    etat.ecran = "test";
    ecranAccueil.hidden = true;
    zone.hidden = false;
    majModeEcran();
    etat.debutQuestion = maintenant();
    afficherQuestion();
    try { window.scrollTo(0, 0); } catch (e) { /* ignore */ }
  }

  function quitterQuestion() {
    var t = maintenant();
    etat.durees[etat.index] = (etat.durees[etat.index] || 0) + Math.max(0, t - etat.debutQuestion);
    etat.debutQuestion = t;
  }

  function questionSuivante() {
    quitterQuestion();
    if (etat.index >= total - 1) {
      terminer();
      return;
    }
    etat.index++;
    afficherQuestion();
  }

  function questionPrecedente() {
    if (etat.index <= 0) return;
    quitterQuestion();
    etat.index--;
    afficherQuestion();
  }

  function terminer() {
    var resultat = calculerResultat();
    etat.resultat = resultat;
    etat.ecran = "resultats";
    majModeEcran();
    afficherResultats(resultat);
    try { window.scrollTo(0, 0); } catch (e) { /* ignore */ }
  }

  /* ---------- Écran de test ---------- */

  function zoneReponseHTML(q, brut) {
    if (q.type === "qcm" || q.type === "vrai_faux") {
      var options = q.type === "qcm" ? q.choix : ["Vrai", "Faux"];
      var lettres = q.type === "qcm" ? LETTRES : ["V", "F"];
      var lignes = options.map(function (option, i) {
        var coche = "";
        if (q.type === "qcm" && brut === i) coche = " checked";
        if (q.type === "vrai_faux" && (brut === true || brut === false)) {
          if ((brut === true && i === 0) || (brut === false && i === 1)) coche = " checked";
        }
        var valeur = q.type === "qcm" ? String(i) : (i === 0 ? "true" : "false");
        return '<label class="choix__item">' +
          '<input class="choix__input" type="radio" name="choix" value="' + valeur + '"' + coche + '>' +
          '<span class="choix__boite"><span class="choix__lettre" aria-hidden="true">' + (lettres[i] || String(i + 1)) + '</span>' +
          '<span class="choix__texte">' + esc(option) + '</span></span></label>';
      }).join("");
      return '<div class="choix" role="radiogroup" aria-labelledby="question-enonce">' + lignes + '</div>';
    }
    if (q.type === "numerique") {
      var valeurNum = brut === null || brut === undefined ? "" : String(brut);
      var unite = q.unite ? '<span class="reponse__unite" aria-hidden="true">' + esc(q.unite) + '</span>' : "";
      var aide = "Virgule ou point acceptés." + (q.unite ? " L'unité est déjà indiquée : n'écrivez que le nombre." : "");
      return '<div class="reponse">' +
        '<input class="reponse__input" type="text" id="reponse" inputmode="decimal" autocomplete="off" spellcheck="false" value="' + esc(valeurNum) + '" aria-labelledby="question-enonce" aria-describedby="reponse-aide">' +
        unite + '</div>' +
        '<p class="reponse__aide" id="reponse-aide">' + esc(aide) + '</p>';
    }
    var valeurTxt = brut === null || brut === undefined ? "" : String(brut);
    return '<div class="reponse">' +
      '<input class="reponse__input" type="text" id="reponse" autocomplete="off" autocapitalize="off" spellcheck="false" value="' + esc(valeurTxt) + '" aria-labelledby="question-enonce" aria-describedby="reponse-aide">' +
      '</div>' +
      '<p class="reponse__aide" id="reponse-aide">Réponse très courte. Les majuscules, les accents et les espaces superflus ne comptent pas.</p>';
  }

  function afficherQuestion() {
    var q = questions[etat.index];
    var comp = competenceParId[q.competence] || { libelle: q.competence };
    var brut = etat.reponses[etat.index];
    var estDerniere = etat.index === total - 1;
    var pctProgression = Math.round(((etat.index + 1) / total) * 100);
    var identite = esc(etat.eleve) + (etat.classe ? " · " + esc(etat.classe) : "");
    zone.innerHTML =
      '<section class="ecran-test" aria-labelledby="question-enonce">' +
        '<div class="test__barre">' +
          '<p class="test__progres-texte" id="test-progres">Question ' + (etat.index + 1) + ' / ' + total + '</p>' +
          '<p class="test__identite"><span>' + identite + '</span></p>' +
        '</div>' +
        '<div class="test__jauge" id="test-jauge" role="progressbar" aria-label="Progression du diagnostic" aria-valuemin="0" aria-valuemax="' + total + '" aria-valuenow="' + (etat.index + 1) + '" aria-valuetext="Question ' + (etat.index + 1) + ' sur ' + total + '">' +
          '<span class="test__jauge-remplie" id="test-jauge-remplie" style="width:' + pctProgression + '%"></span>' +
        '</div>' +
        '<div class="question" id="question" tabindex="-1" aria-labelledby="question-enonce">' +
          '<p class="question__meta"><span class="question__competence">' + esc(comp.libelle) + '</span><span class="question__type">' + esc(TYPES_LIBELLES[q.type] || "Question") + '</span></p>' +
          '<h2 class="question__enonce" id="question-enonce">' + esc(q.enonce) + '</h2>' +
          zoneReponseHTML(q, brut) +
        '</div>' +
        '<div class="test__actions">' +
          '<button type="button" class="btn btn--secondaire" id="btn-precedent"' + (etat.index === 0 ? " disabled" : "") + '>Précédent</button>' +
          '<span class="test__aide-clavier" aria-hidden="true">Entrée pour valider</span>' +
          '<button type="button" class="btn btn--principal" id="btn-suivant">' + (estDerniere ? "Voir mes résultats" : "Suivant") + '</button>' +
        '</div>' +
        '<p class="test__note">Une question sans réponse est comptée comme incorrecte. Vous pouvez revenir en arrière à tout moment.</p>' +
      '</section>';

    var precedent = document.getElementById("btn-precedent");
    var suivant = document.getElementById("btn-suivant");
    if (precedent) precedent.addEventListener("click", questionPrecedente);
    if (suivant) suivant.addEventListener("click", questionSuivante);

    var radios = zone.querySelectorAll('input[name="choix"]');
    Array.prototype.forEach.call(radios, function (radio) {
      radio.addEventListener("change", function () {
        if (!radio.checked) return;
        if (q.type === "qcm") etat.reponses[etat.index] = parseInt(radio.value, 10);
        else etat.reponses[etat.index] = radio.value === "true";
      });
    });
    var champ = document.getElementById("reponse");
    if (champ) {
      champ.addEventListener("input", function () {
        etat.reponses[etat.index] = champ.value;
      });
    }

    zone.onkeydown = function (evenement) {
      if (evenement.key !== "Enter" || evenement.defaultPrevented) return;
      var cible = evenement.target;
      if (cible && cible.tagName === "INPUT" && cible.type !== "submit" && cible.type !== "button") {
        evenement.preventDefault();
        questionSuivante();
      }
    };

    var carte = document.getElementById("question");
    if (carte) {
      try { carte.focus({ preventScroll: true }); } catch (e) { try { carte.focus(); } catch (e2) { /* ignore */ } }
    }
  }

  /* ---------- Écran de résultats ---------- */

  function blocPistes() {
    var morceaux = [];
    var classeEleve = aliasClasse[normaliserTexte(etat.classe)] || "";
    (donnees.competences || []).forEach(function (comp) {
      var activites = (comp.activites || []).slice();
      var notes = comp.notes || [];
      if (classeEleve) {
        var deLaClasse = activites.filter(function (a) { return a.classe === classeEleve; });
        if (deLaClasse.length) activites = deLaClasse;
      }
      var vues = {};
      activites = activites.filter(function (a) {
        if (vues[a.id]) return false;
        vues[a.id] = true;
        return true;
      });
      if (!activites.length && !notes.length) return;
      var liens = activites.map(function (a) {
        var niveauCourt = a.classe_court ? ' <span class="piste__niveau">(' + esc(a.classe_court) + ')</span>' : "";
        return '<li><a href="' + esc(a.href) + '" target="_blank" rel="noopener">' + esc(a.titre) + niveauCourt +
          '<span class="sr-only"> (nouvel onglet)</span></a></li>';
      }).join("");
      var notesHtml = notes.map(function (n) { return "<li>" + esc(n) + "</li>"; }).join("");
      morceaux.push(
        '<article class="piste">' +
          '<h4 class="piste__titre">' + esc(comp.libelle) + '</h4>' +
          (activites.length ? '<p class="piste__sous">Activités conseillées</p><ul class="piste__liens">' + liens + '</ul>' : "") +
          (notes.length ? '<p class="piste__sous">Pour aller plus loin</p><ul class="piste__notes">' + notesHtml + '</ul>' : "") +
        '</article>'
      );
    });
    if (!morceaux.length) return "";
    return '<section class="bilan-section" aria-labelledby="titre-pistes">' +
      '<h3 id="titre-pistes">Pistes de travail</h3>' +
      '<p class="bilan-section__intro">À travailler en priorité ou à approfondir, selon votre profil. Les activités s\'ouvrent dans un nouvel onglet.</p>' +
      '<div class="pistes">' + morceaux.join("") + '</div>' +
    '</section>';
  }

  function blocCorrections(resultat) {
    var lignes = questions.map(function (q, i) {
      var comp = competenceParId[q.competence] || { libelle: q.competence };
      var ev = resultat.evaluations[i];
      var statut = ev.correct
        ? '<span class="correction__statut correction__statut--ok">Correct</span>'
        : '<span class="correction__statut correction__statut--ko">À revoir</span>';
      var votre = ev.affichage
        ? '<span class="' + (ev.correct ? "correction__bonne" : "correction__mauvaise") + '">' + esc(ev.affichage) + '</span>'
        : '<span class="correction__sans">Sans réponse</span>';
      var explication = q.explication
        ? '<div class="correction__explication"><strong>Explication</strong>' + esc(q.explication) + '</div>'
        : "";
      return '<details class="correction">' +
        '<summary>' +
          '<span class="correction__num">Q' + (i + 1) + '</span>' +
          '<span class="correction__competence">' + esc(comp.libelle) + '</span>' +
          '<span class="correction__resume">' + esc(q.enonce) + '</span>' +
          statut +
        '</summary>' +
        '<div class="correction__corps">' +
          '<p class="correction__ligne"><strong>Énoncé</strong>' + esc(q.enonce) + '</p>' +
          '<p class="correction__ligne"><strong>Votre réponse</strong>' + votre + '</p>' +
          '<p class="correction__ligne"><strong>Bonne réponse</strong><span class="correction__bonne">' + esc(ev.bonneAffichage) + '</span></p>' +
          explication +
        '</div>' +
      '</details>';
    }).join("");
    return '<section class="bilan-section" aria-labelledby="titre-detail">' +
      '<h3 id="titre-detail">Détail des questions</h3>' +
      '<p class="bilan-section__intro">Dépliez chaque question pour revoir l\'énoncé, votre réponse et l\'explication.</p>' +
      '<div class="corrections">' + lignes + '</div>' +
    '</section>';
  }

  function lienChapitreHTML() {
    if (!etat.chapitre) return "";
    return '<a class="btn btn--secondaire" href="' + esc(etat.chapitre.href) + '" id="btn-retour-chapitre">Retour au chapitre</a>';
  }

  function afficherResultats(resultat) {
    var niveauGlobal = niveauPour(resultat.pct);
    var classeNiveau = "niveau-badge niveau-badge--" + niveauGlobal.index;
    var jaugeGlobale = "jauge-c" + Math.max(0, Math.min(5, niveauGlobal.index));
    var dureeSec = resultat.dureeTotale;
    var profilLignes = resultat.profil.map(function (p) {
      var comp = competenceParId[p.competence] || { libelle: p.libelle };
      var pct = p.total ? (p.score / p.total) * 100 : 0;
      var nv = niveauPour(pct);
      var seuilsHtml = seuils.filter(function (s) { return s.min > 0 && s.min < 100; }).map(function (s) {
        return '<span class="profil-ligne__seuil" style="left:' + s.min + '%"></span>';
      }).join("");
      return '<li class="profil-ligne">' +
        '<div class="profil-ligne__haut">' +
          '<span class="profil-ligne__libelle">' + esc(comp.libelle) + '</span>' +
          '<span class="profil-ligne__score">' + p.score + ' / ' + p.total + ' · ' + esc(nv.code) + '</span>' +
        '</div>' +
        '<div class="profil-ligne__jauge ' + classeJauge(nv.index) + '" role="img" aria-label="' + esc(comp.libelle) + ' : ' + p.score + ' sur ' + p.total + ', ' + esc(nv.libelle) + '">' +
          '<span class="profil-ligne__remplie ' + classeJauge(nv.index) + '" style="width:' + Math.max(0, Math.min(100, pct)) + '%"></span>' + seuilsHtml +
        '</div>' +
        '<p class="profil-ligne__niveau">' + esc(nv.libelle) + '</p>' +
      '</li>';
    }).join("");

    var identite = esc(etat.eleve) + (etat.classe ? " · " + esc(etat.classe) : "");
    var chapitreLie = etat.chapitre
      ? '<span>Chapitre : ' + esc(etat.chapitre.titre) + '</span>'
      : "";
    var dateLisible = dateLongue(resultat.date);

    zone.innerHTML =
      '<section class="ecran-resultats" aria-labelledby="titre-resultats">' +
        '<header class="bilan-entete">' +
          '<p class="surtitre"><span class="surtitre__trait" aria-hidden="true"></span>Bilan du diagnostic</p>' +
          '<h2 class="bilan-entete__titre" id="titre-resultats" tabindex="-1">Votre bilan</h2>' +
          '<p class="bilan-entete__identite"><span><strong>' + identite + '</strong></span><span>' + esc(dateLisible) + '</span><span>Durée : ' + esc(dureeLisible(dureeSec)) + '</span>' + chapitreLie + '</p>' +
        '</header>' +
        '<div class="bilan-grille">' +
          '<section class="bilan-score" aria-labelledby="titre-score">' +
            '<p class="bilan-score__label" id="titre-score">Score global</p>' +
            '<p class="bilan-score__chiffre"><strong>' + resultat.score + '</strong><span>/ ' + resultat.total + '</span></p>' +
            '<p class="bilan-score__pct">' + esc(pourcentTexte(resultat.pct)) + ' de réussite</p>' +
            '<p class="' + classeNiveau + '"><span class="niveau-badge__code">' + esc(niveauGlobal.code) + '</span><span>' + esc(niveauGlobal.libelle) + '</span></p>' +
            '<div class="bilan-score__jauge ' + jaugeGlobale + '" role="img" aria-label="Score global : ' + resultat.score + ' sur ' + resultat.total + ', ' + esc(niveauGlobal.libelle) + '"><span style="width:' + Math.max(0, Math.min(100, resultat.pct)) + '%"></span></div>' +
            '<p class="bilan-score__repere">' + esc(donnees.statut === "pilote" ? "Diagnostic pilote — outil de positionnement" : "Diagnostic de positionnement") + '</p>' +
          '</section>' +
          '<section class="bilan-profil" aria-labelledby="titre-profil">' +
            '<h3 class="bilan-sous-titre" id="titre-profil">Profil par compétence</h3>' +
            '<ul class="profil-liste">' + profilLignes + '</ul>' +
          '</section>' +
        '</div>' +
        blocPistes() +
        blocCorrections(resultat) +
        '<div class="bilan-actions">' +
          '<button type="button" class="btn btn--principal" id="btn-export-json">Télécharger mon bilan (.json)</button>' +
          '<button type="button" class="btn btn--secondaire" id="btn-export-cle">Télécharger la clé (.txt)</button>' +
          '<button type="button" class="btn btn--secondaire" id="btn-imprimer">' + iconeImprimer() + ' Imprimer</button>' +
          '<button type="button" class="btn btn--secondaire" id="btn-refaire">Refaire</button>' +
          lienChapitreHTML() +
        '</div>' +
        '<p class="bilan-export-note" id="bilan-export-note" role="status" aria-live="polite"></p>' +
        '<p class="bilan-note">Le fichier .json s\'importe dans <a href="../enseignant/analyse-evaluations.html">Analyse_Evaluations</a> (espace enseignant) ; la clé .txt sert au mode paranoïaque. Aucune donnée n\'est envoyée : tout reste dans votre navigateur et dans les fichiers téléchargés.</p>' +
      '</section>';

    var note = document.getElementById("bilan-export-note");
    var boutonJson = document.getElementById("btn-export-json");
    var boutonCle = document.getElementById("btn-export-cle");
    var boutonImprimer = document.getElementById("btn-imprimer");
    var boutonRefaire = document.getElementById("btn-refaire");

    function nomBase() {
      return "copie_" + nettoyerFichier(etat.eleve, "anonyme") + "_" + nettoyerFichier(donnees.classe_export || donnees.titre, "diagnostic");
    }

    if (boutonJson) {
      boutonJson.addEventListener("click", function () {
        var copie = resultat.copie;
        var nom = nomBase() + "_" + copie.cle_hash + ".json";
        var ok = telecharger(nom, JSON.stringify(copie, null, 2), "application/json;charset=utf-8");
        if (note) note.textContent = ok ? "Bilan téléchargé : " + nom : "Le téléchargement a échoué. Vérifiez les paramètres de votre navigateur.";
      });
    }
    if (boutonCle) {
      boutonCle.addEventListener("click", function () {
        var copie = resultat.copie;
        var nom = "cle_" + nettoyerFichier(etat.eleve, "anonyme") + "_" + nettoyerFichier(donnees.classe_export || donnees.titre, "diagnostic") + "_" + copie.cle_hash + ".txt";
        var lignes = [
          "Diagnostic : " + (donnees.classe_export || donnees.titre),
          "Élève : " + copie.eleve,
          "Classe : " + copie.classe,
          "Date : " + copie.horodatage,
          "Clé (hash) : " + copie.cle_hash,
          "Score : " + copie.score + " / " + copie.total,
          "Niveau : " + resultat.niveau.code,
          ""
        ];
        var ok = telecharger(nom, lignes.join("\r\n"), "text/plain;charset=utf-8");
        if (note) note.textContent = ok ? "Clé téléchargée : " + nom : "Le téléchargement a échoué. Vérifiez les paramètres de votre navigateur.";
      });
    }
    if (boutonImprimer) {
      boutonImprimer.addEventListener("click", function () {
        try { window.print(); } catch (e) { /* ignore */ }
      });
    }
    if (boutonRefaire) {
      boutonRefaire.addEventListener("click", function () {
        demarrer();
        try { window.scrollTo(0, 0); } catch (e) { /* ignore */ }
      });
    }

    var titre = document.getElementById("titre-resultats");
    if (titre) {
      try { titre.focus({ preventScroll: true }); } catch (e) { try { titre.focus(); } catch (e2) { /* ignore */ } }
    }
  }

  function iconeImprimer() {
    return '<svg class="ico" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><path d="M4.5 6V2.5h7V6M4.5 11.5H3a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v3.5a1 1 0 0 1-1 1h-1.5M4.5 9.5h7v4h-7z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>';
  }

  /* ---------- Impression : ouvrir les corrections ---------- */

  var detailsOuverts = null;
  window.addEventListener("beforeprint", function () {
    if (etat.ecran !== "resultats") return;
    detailsOuverts = [];
    Array.prototype.forEach.call(document.querySelectorAll(".correction"), function (d) {
      if (!d.open) { detailsOuverts.push(d); d.open = true; }
    });
  });
  window.addEventListener("afterprint", function () {
    if (detailsOuverts) {
      detailsOuverts.forEach(function (d) { d.open = false; });
      detailsOuverts = null;
    }
  });

  /* ---------- Démarrage ---------- */

  (function initialiser() {
    lireURL();
    formDemarrage.addEventListener("submit", function (evenement) {
      evenement.preventDefault();
      etat.eleve = (champEleve && champEleve.value.trim()) ? champEleve.value.trim() : "Anonyme";
      etat.classe = champClasse ? champClasse.value.trim() : "";
      demarrer();
    });
  })();
})();
