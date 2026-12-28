/* ==========================================================================
   Parcours — Maths & Sciences · portail.js
   Recherche, filtres et URL partageable pour l'accueil (chapitres) et la page
   Activités. Aucune dépendance, aucun fetch. Utilisable en file://.
   ========================================================================== */
(function () {
  "use strict";

  var page = document.body ? document.body.getAttribute("data-page") : "";

  /* ---------- Utilitaires partagés ---------- */

  function normaliser(texte) {
    var s = String(texte == null ? "" : texte).toLowerCase();
    s = s.replace(/œ/g, "oe").replace(/æ/g, "ae").replace(/×/g, "x");
    if (typeof s.normalize === "function") {
      s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    }
    return s.replace(/[^a-z0-9]+/g, " ").trim();
  }

  function decouper(texte) {
    var n = normaliser(texte);
    return n ? n.split(" ") : [];
  }

  function correspond(rechercheNormalisee, tokens) {
    if (!tokens.length) return true;
    var texte = " " + (rechercheNormalisee || "") + " ";
    for (var i = 0; i < tokens.length; i++) {
      if (texte.indexOf(" " + tokens[i]) === -1) return false;
    }
    return true;
  }

  function mouvementReduit() {
    try {
      return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch (e) {
      return false;
    }
  }

  function defilerVers(cible, bloc) {
    if (!cible) return;
    try {
      cible.scrollIntoView({ behavior: mouvementReduit() ? "auto" : "smooth", block: bloc || "start" });
    } catch (e) {
      cible.scrollIntoView();
    }
  }

  function lireParams() {
    try {
      return new URLSearchParams(window.location.search);
    } catch (e) {
      return null;
    }
  }

  function ecrireURL(params) {
    try {
      var url = new URL(window.location.href);
      var sp = new URLSearchParams();
      Object.keys(params).forEach(function (cle) {
        var valeur = params[cle];
        if (valeur !== "" && valeur !== null && valeur !== undefined) sp.set(cle, valeur);
      });
      var requete = sp.toString();
      url.search = requete ? "?" + requete : "";
      window.history.replaceState(null, "", url.href);
    } catch (e) {
      /* history.replaceState indisponible (file://, navigateur ancien) : on continue sans URL. */
    }
  }

  function estChampEdition(cible) {
    if (!cible) return false;
    var balise = (cible.tagName || "").toLowerCase();
    return balise === "input" || balise === "textarea" || balise === "select" || cible.isContentEditable === true;
  }

  function libelleFiltre(bouton) {
    var clone = bouton.cloneNode(true);
    var aRetirer = clone.querySelectorAll(".filtre__compte, .filtre__puce, .filtre__etoile, .ico");
    for (var i = 0; i < aRetirer.length; i++) aRetirer[i].parentNode.removeChild(aRetirer[i]);
    return clone.textContent.replace(/\s+/g, " ").trim();
  }

  function pluriel(n, singulier, pluriel_) {
    return n <= 1 ? singulier : (pluriel_ || singulier + "s");
  }

  function brancherRaccourcis(input) {
    if (!input) return;
    document.addEventListener("keydown", function (evenement) {
      if (evenement.defaultPrevented || evenement.ctrlKey || evenement.metaKey || evenement.altKey) return;
      if (evenement.key === "/" && !estChampEdition(evenement.target)) {
        evenement.preventDefault();
        try {
          var rect = input.getBoundingClientRect();
          if (rect.top < 0 || rect.bottom > window.innerHeight) {
            input.scrollIntoView({ behavior: mouvementReduit() ? "auto" : "smooth", block: "center" });
          }
        } catch (e) { /* ignore */ }
        input.focus();
        if (input.value) {
          try { input.select(); } catch (e2) { /* ignore */ }
        }
      }
    });
  }

  /* ======================================================================
     ACCUEIL — filtres classe / matière / recherche sur les chapitres
     ====================================================================== */
  function initAccueil() {
    var input = document.getElementById("recherche-chapitres");
    var form = document.getElementById("form-chapitres");
    var effacer = document.getElementById("effacer-chapitres");
    var compteurNb = document.getElementById("compteur-chapitres");
    var compteurTexte = document.getElementById("compteur-chapitres-texte");
    var reinitialiser = document.getElementById("reinitialiser-parcours");
    var reinitialiserVide = document.getElementById("reinitialiser-parcours-vide");
    var vide = document.getElementById("vide-parcours");
    var videRequete = document.getElementById("vide-parcours-requete");
    var liste = document.getElementById("liste-chapitres");
    if (!input || !liste) return;

    var cartes = Array.prototype.slice.call(liste.querySelectorAll(".chapitre-carte"));
    var groupesClasse = Array.prototype.slice.call(liste.querySelectorAll(".classe-groupe"));
    var groupesMatiere = Array.prototype.slice.call(liste.querySelectorAll(".groupe-matiere"));
    var boutonsClasse = Array.prototype.slice.call(document.querySelectorAll(".classe-carte[data-classe]"));
    var boutonsMatiere = Array.prototype.slice.call(document.querySelectorAll('.filtre[data-filtre="matiere"]'));

    var classesValides = boutonsClasse.map(function (b) { return b.getAttribute("data-classe"); });
    var matieresValides = boutonsMatiere.map(function (b) { return b.getAttribute("data-valeur"); });
    var libellesClasses = {};
    boutonsClasse.forEach(function (b) {
      var nom = b.querySelector(".classe-carte__nom");
      libellesClasses[b.getAttribute("data-classe")] = nom ? nom.textContent.trim() : b.getAttribute("data-classe");
    });
    var libellesMatieres = {};
    boutonsMatiere.forEach(function (b) { libellesMatieres[b.getAttribute("data-valeur")] = libelleFiltre(b); });

    var total = cartes.length;
    var etat = { q: "", classe: "", matiere: "" };
    var etatImpression = null;

    function actif() {
      return etat.q.trim() !== "" || etat.classe !== "" || etat.matiere !== "";
    }

    function lireURL() {
      var p = lireParams();
      if (!p) { etat.q = ""; etat.classe = ""; etat.matiere = ""; return; }
      etat.q = p.get("q") || "";
      var classe = p.get("classe") || "";
      etat.classe = classesValides.indexOf(classe) !== -1 ? classe : "";
      var matiere = p.get("matiere") || "";
      etat.matiere = matieresValides.indexOf(matiere) !== -1 ? matiere : "";
    }

    function majURL() {
      ecrireURL({ classe: etat.classe, matiere: etat.matiere, q: etat.q.trim() });
    }

    function majEffacer() {
      if (effacer) effacer.hidden = input.value === "";
    }

    function appliquer() {
      var tokens = decouper(etat.q);
      var filtresActifs = actif();
      var visibles = 0;

      cartes.forEach(function (carte) {
        var ok = (!etat.classe || carte.getAttribute("data-classe") === etat.classe) &&
                 (!etat.matiere || carte.getAttribute("data-matiere") === etat.matiere) &&
                 correspond(carte.getAttribute("data-search"), tokens);
        carte.hidden = !ok;
        if (ok) visibles++;
      });

      groupesMatiere.forEach(function (groupe) {
        groupe.hidden = !groupe.querySelector(".chapitre-carte:not([hidden])");
      });
      groupesClasse.forEach(function (groupe) {
        var n = groupe.querySelectorAll(".chapitre-carte:not([hidden])").length;
        groupe.hidden = n === 0;
        var compte = groupe.querySelector(".compte-texte");
        if (compte) {
          var totalGroupe = parseInt(compte.getAttribute("data-total"), 10) || 0;
          compte.textContent = filtresActifs
            ? n + " / " + totalGroupe + " " + pluriel(totalGroupe, "chapitre")
            : totalGroupe + " " + pluriel(totalGroupe, "chapitre");
        }
      });

      boutonsClasse.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-classe") === etat.classe ? "true" : "false");
      });
      boutonsMatiere.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-valeur") === etat.matiere ? "true" : "false");
      });

      if (compteurNb) compteurNb.textContent = String(visibles);
      if (compteurTexte) {
        compteurTexte.textContent = pluriel(visibles, "chapitre") + (filtresActifs ? " sur " + total : "");
      }

      if (vide) {
        vide.hidden = visibles !== 0;
        if (videRequete) {
          var morceaux = [];
          if (etat.q.trim() !== "") morceaux.push("Recherche « " + etat.q.trim() + " »");
          if (etat.classe) morceaux.push("Classe " + (libellesClasses[etat.classe] || etat.classe));
          if (etat.matiere) morceaux.push("Matière " + (libellesMatieres[etat.matiere] || etat.matiere));
          videRequete.textContent = morceaux.join(" · ");
        }
      }
      majEffacer();
    }

    function reinitialiserAccueil(versRecherche) {
      etat.q = "";
      etat.classe = "";
      etat.matiere = "";
      input.value = "";
      appliquer();
      majURL();
      if (versRecherche) {
        try { input.focus({ preventScroll: true }); } catch (e) { input.focus(); }
      }
    }

    lireURL();
    input.value = etat.q;
    appliquer();

    input.addEventListener("input", function () {
      etat.q = input.value;
      appliquer();
      majURL();
    });

    if (form) {
      form.addEventListener("submit", function (evenement) {
        evenement.preventDefault();
        var cible = (vide && !vide.hidden) ? vide : (document.getElementById("liste-chapitres") || liste);
        defilerVers(cible, "start");
      });
    }

    if (effacer) {
      effacer.addEventListener("click", function () {
        input.value = "";
        etat.q = "";
        appliquer();
        majURL();
        input.focus();
      });
    }

    boutonsClasse.forEach(function (bouton) {
      bouton.addEventListener("click", function () {
        var valeur = bouton.getAttribute("data-classe");
        etat.classe = etat.classe === valeur ? "" : valeur;
        appliquer();
        majURL();
      });
    });

    boutonsMatiere.forEach(function (bouton) {
      bouton.addEventListener("click", function () {
        var valeur = bouton.getAttribute("data-valeur");
        etat.matiere = (valeur !== "" && etat.matiere === valeur) ? "" : valeur;
        appliquer();
        majURL();
      });
    });

    if (reinitialiser) reinitialiser.addEventListener("click", function () { reinitialiserAccueil(false); });
    if (reinitialiserVide) reinitialiserVide.addEventListener("click", function () { reinitialiserAccueil(true); });

    brancherRaccourcis(input);

    document.addEventListener("keydown", function (evenement) {
      if (evenement.key === "Escape" && !evenement.defaultPrevented && input.value !== "") {
        evenement.preventDefault();
        input.value = "";
        etat.q = "";
        appliquer();
        majURL();
        if (!estChampEdition(evenement.target)) {
          try { input.focus(); } catch (e) { /* ignore */ }
        }
      }
    });

    window.addEventListener("popstate", function () {
      lireURL();
      input.value = etat.q;
      appliquer();
    });
    window.addEventListener("pageshow", function (evenement) {
      if (evenement.persisted) {
        lireURL();
        input.value = etat.q;
        appliquer();
      }
    });

    window.addEventListener("beforeprint", function () {
      etatImpression = [];
      Array.prototype.forEach.call(document.querySelectorAll(".chapitre-carte[hidden], .groupe-matiere[hidden], .classe-groupe[hidden]"), function (el) {
        etatImpression.push(el);
        el.hidden = false;
      });
    });
    window.addEventListener("afterprint", function () {
      if (etatImpression) {
        etatImpression.forEach(function (el) { el.hidden = true; });
        etatImpression = null;
        appliquer();
      }
    });
  }

  /* ======================================================================
     ACTIVITÉS — recherche, filtres, URL partagée
     ====================================================================== */
  function initActivites() {
    var input = document.getElementById("recherche");
    var form = document.getElementById("form-recherche");
    var effacer = document.getElementById("effacer-recherche");
    var raccourci = document.getElementById("raccourci-recherche");
    var compteurNb = document.getElementById("compteur-nb");
    var compteurTexte = document.getElementById("compteur-texte");
    var reinitialiser = document.getElementById("reinitialiser");
    var reinitialiserVide = document.getElementById("reinitialiser-vide");
    var vide = document.getElementById("vide");
    var videRequete = document.getElementById("vide-requete");
    var liste = document.querySelector(".catalogue__liste");
    if (!input || !liste) return;

    var cartes = Array.prototype.slice.call(liste.querySelectorAll(".carte"));
    var sections = Array.prototype.slice.call(liste.querySelectorAll(".niveau"));
    var groupes = Array.prototype.slice.call(liste.querySelectorAll(".groupe-matiere"));
    var boutons = Array.prototype.slice.call(document.querySelectorAll(".filtre"));
    var suggestions = Array.prototype.slice.call(document.querySelectorAll(".suggestion"));

    var valeurs = { niveau: [], matiere: [], type: [] };
    var libelles = { niveau: {}, matiere: {}, type: {} };
    boutons.forEach(function (b) {
      var filtre = b.getAttribute("data-filtre");
      if (filtre === "selection") return;
      if (!valeurs[filtre]) return;
      var valeur = b.getAttribute("data-valeur");
      valeurs[filtre].push(valeur);
      libelles[filtre][valeur] = libelleFiltre(b);
    });

    var total = cartes.length;
    var etat = { q: "", niveau: "", matiere: "", type: "", selection: false };
    var etatImpression = null;

    function actif() {
      return etat.q.trim() !== "" || etat.niveau !== "" || etat.matiere !== "" || etat.type !== "" || etat.selection;
    }

    function lireURL() {
      var p = lireParams();
      if (!p) { etat.q = ""; etat.niveau = ""; etat.matiere = ""; etat.type = ""; etat.selection = false; return; }
      etat.q = p.get("q") || "";
      var n = p.get("niveau") || "";
      etat.niveau = valeurs.niveau.indexOf(n) !== -1 ? n : "";
      var m = p.get("matiere") || "";
      etat.matiere = valeurs.matiere.indexOf(m) !== -1 ? m : "";
      var t = p.get("type") || "";
      etat.type = valeurs.type.indexOf(t) !== -1 ? t : "";
      etat.selection = p.get("selection") === "1";
    }

    function majURL() {
      ecrireURL({
        q: etat.q.trim(),
        niveau: etat.niveau,
        matiere: etat.matiere,
        type: etat.type,
        selection: etat.selection ? "1" : ""
      });
    }

    function majEffacer() {
      if (effacer) effacer.hidden = input.value === "";
      if (raccourci) raccourci.hidden = input.value !== "";
    }

    function appliquer() {
      var tokens = decouper(etat.q);
      var filtresActifs = actif();
      var visibles = 0;

      cartes.forEach(function (carte) {
        var ok = (!etat.niveau || carte.getAttribute("data-niveau") === etat.niveau) &&
                 (!etat.matiere || carte.getAttribute("data-matiere") === etat.matiere) &&
                 (!etat.type || carte.getAttribute("data-livrable") === etat.type) &&
                 (!etat.selection || carte.getAttribute("data-favori") === "true") &&
                 correspond(carte.getAttribute("data-search"), tokens);
        carte.hidden = !ok;
        if (ok) visibles++;
      });

      groupes.forEach(function (groupe) {
        groupe.hidden = !groupe.querySelector(".carte:not([hidden])");
      });
      sections.forEach(function (section) {
        var n = section.querySelectorAll(".carte:not([hidden])").length;
        section.hidden = n === 0;
        var compte = section.querySelector(".compte-texte");
        if (compte) {
          var totalSection = parseInt(compte.getAttribute("data-total"), 10) || 0;
          compte.textContent = filtresActifs
            ? n + " / " + totalSection + " " + pluriel(totalSection, "activité")
            : totalSection + " " + pluriel(totalSection, "activité");
        }
      });

      boutons.forEach(function (b) {
        var filtre = b.getAttribute("data-filtre");
        var valeur = b.getAttribute("data-valeur");
        var presse;
        if (filtre === "selection") presse = etat.selection;
        else presse = etat[filtre] === valeur;
        b.setAttribute("aria-pressed", presse ? "true" : "false");
      });

      if (compteurNb) compteurNb.textContent = String(visibles);
      if (compteurTexte) {
        var texte = pluriel(visibles, "activité") + " affichée" + (visibles > 1 ? "s" : "");
        if (filtresActifs) texte += " sur " + total;
        compteurTexte.textContent = texte;
      }

      if (vide) {
        vide.hidden = visibles !== 0;
        if (videRequete) {
          var morceaux = [];
          if (etat.q.trim() !== "") morceaux.push("Recherche « " + etat.q.trim() + " »");
          if (etat.niveau) morceaux.push("Niveau " + etat.niveau);
          if (etat.matiere) morceaux.push("Matière " + (libelles.matiere[etat.matiere] || etat.matiere));
          if (etat.type) morceaux.push("Type " + (libelles.type[etat.type] || etat.type));
          if (etat.selection) morceaux.push("Sélection de l'enseignant");
          videRequete.textContent = morceaux.join(" · ");
        }
      }
      majEffacer();
    }

    function reinitialiserTout(versRecherche) {
      etat.q = "";
      etat.niveau = "";
      etat.matiere = "";
      etat.type = "";
      etat.selection = false;
      input.value = "";
      appliquer();
      majURL();
      if (versRecherche) {
        try { input.focus({ preventScroll: true }); } catch (e) { input.focus(); }
      }
    }

    function appliquerSuggestion(valeur) {
      input.value = valeur;
      etat.q = valeur;
      appliquer();
      majURL();
      try { input.focus({ preventScroll: true }); } catch (e) { input.focus(); }
      defilerVers(document.querySelector(".catalogue") || liste, "start");
    }

    lireURL();
    input.value = etat.q;
    appliquer();

    input.addEventListener("input", function () {
      etat.q = input.value;
      appliquer();
      majURL();
    });

    if (form) {
      form.addEventListener("submit", function (evenement) {
        evenement.preventDefault();
        var cible = (vide && !vide.hidden) ? vide : (document.querySelector(".catalogue") || liste);
        defilerVers(cible, "start");
      });
    }

    if (effacer) {
      effacer.addEventListener("click", function () {
        input.value = "";
        etat.q = "";
        appliquer();
        majURL();
        input.focus();
      });
    }

    suggestions.forEach(function (bouton) {
      bouton.addEventListener("click", function () {
        appliquerSuggestion(bouton.getAttribute("data-suggestion") || "");
      });
    });

    boutons.forEach(function (bouton) {
      bouton.addEventListener("click", function () {
        var filtre = bouton.getAttribute("data-filtre");
        var valeur = bouton.getAttribute("data-valeur");
        if (filtre === "selection") {
          etat.selection = !etat.selection;
        } else if (filtre === "niveau" || filtre === "matiere" || filtre === "type") {
          etat[filtre] = (valeur !== "" && etat[filtre] === valeur) ? "" : valeur;
        }
        appliquer();
        majURL();
      });
    });

    if (reinitialiser) reinitialiser.addEventListener("click", function () { reinitialiserTout(false); });
    if (reinitialiserVide) reinitialiserVide.addEventListener("click", function () { reinitialiserTout(true); });

    brancherRaccourcis(input);

    document.addEventListener("keydown", function (evenement) {
      if (evenement.key === "Escape" && !evenement.defaultPrevented && input.value !== "") {
        evenement.preventDefault();
        input.value = "";
        etat.q = "";
        appliquer();
        majURL();
        if (!estChampEdition(evenement.target)) {
          try { input.focus(); } catch (e) { /* ignore */ }
        }
      }
    });

    window.addEventListener("popstate", function () {
      lireURL();
      input.value = etat.q;
      appliquer();
    });
    window.addEventListener("pageshow", function (evenement) {
      if (evenement.persisted) {
        lireURL();
        input.value = etat.q;
        appliquer();
      }
    });

    window.addEventListener("beforeprint", function () {
      etatImpression = [];
      Array.prototype.forEach.call(document.querySelectorAll(".carte[hidden], .niveau[hidden], .groupe-matiere[hidden]"), function (el) {
        etatImpression.push(el);
        el.hidden = false;
      });
    });
    window.addEventListener("afterprint", function () {
      if (etatImpression) {
        etatImpression.forEach(function (el) { el.hidden = true; });
        etatImpression = null;
        appliquer();
      }
    });
  }

  if (page === "accueil") initAccueil();
  else if (page === "activites") initActivites();
})();
