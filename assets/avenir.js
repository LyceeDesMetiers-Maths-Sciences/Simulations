/* ==========================================================================
   Simulations à venir — filtre par matière (progressive enhancement).
   Sans JavaScript, tous les emplacements restent visibles ; le message
   <noscript> de la page l'indique. Aucune dépendance, aucune requête réseau.
   ========================================================================== */
(function () {
  'use strict';

  var zone = document.getElementById('avenir-filtres');
  if (!zone) return;

  var boutons = Array.prototype.slice.call(zone.querySelectorAll('.filtre[data-filtre="matiere"]'));
  var cartes = Array.prototype.slice.call(document.querySelectorAll('.avenir-carte'));
  var matieres = Array.prototype.slice.call(document.querySelectorAll('.avenir-matiere'));
  var classes = Array.prototype.slice.call(document.querySelectorAll('.avenir-classe'));
  var liensClasses = Array.prototype.slice.call(document.querySelectorAll('.avenir-sommaire__lien[data-classe]'));
  var compteurNb = document.getElementById('avenir-compteur-nb');
  var compteurTexte = document.getElementById('avenir-compteur-texte');
  var vide = document.getElementById('avenir-vide');
  var reinitialiserVide = document.getElementById('avenir-reinitialiser-vide');
  var total = cartes.length;
  var etat = { matiere: '' };
  var etatImpression = null;

  if (!boutons.length || !cartes.length) return;

  function espaces(n) {
    return n + ' espace' + (n > 1 ? 's' : '') + ' réservé' + (n > 1 ? 's' : '');
  }

  function appliquer() {
    var visibles = 0;
    cartes.forEach(function (carte) {
      var ok = !etat.matiere || carte.getAttribute('data-matiere') === etat.matiere;
      carte.hidden = !ok;
      if (ok) visibles += 1;
    });

    matieres.forEach(function (matiere) {
      matiere.hidden = !matiere.querySelector('.avenir-carte:not([hidden])');
    });

    classes.forEach(function (classe) {
      var n = classe.querySelectorAll('.avenir-carte:not([hidden])').length;
      classe.hidden = n === 0;
      var compte = classe.querySelector('[data-compte-classe]');
      if (compte) {
        var totalClasse = parseInt(compte.getAttribute('data-total'), 10) || 0;
        compte.textContent = etat.matiere
          ? n + ' / ' + espaces(totalClasse)
          : espaces(totalClasse);
      }
      var lien = liensClasses.filter(function (l) { return l.getAttribute('data-classe') === classe.getAttribute('data-classe'); })[0];
      if (lien) {
        lien.hidden = n === 0;
        var compteLien = lien.querySelector('[data-compte-sommaire]');
        if (compteLien) {
          var totalLien = parseInt(compteLien.getAttribute('data-total'), 10) || 0;
          compteLien.textContent = etat.matiere ? n + '/' + totalLien : String(totalLien);
        }
      }
    });

    // Filet de sécurité : aucun lien de sommaire ne doit pointer vers une classe masquée.
    liensClasses.forEach(function (lien) {
      var cible = document.getElementById('classe-' + String(lien.getAttribute('data-classe') || '').toLowerCase());
      lien.hidden = !cible || cible.hidden;
    });

    boutons.forEach(function (bouton) {
      bouton.setAttribute('aria-pressed', bouton.getAttribute('data-valeur') === etat.matiere ? 'true' : 'false');
    });

    if (compteurNb) compteurNb.textContent = String(visibles);
    if (compteurTexte) {
      compteurTexte.textContent = 'espace' + (visibles > 1 ? 's' : '') + ' réservé' + (visibles > 1 ? 's' : '') + ' affiché' + (visibles > 1 ? 's' : '') + (etat.matiere ? ' sur ' + total : '');
    }
    if (vide) vide.hidden = visibles !== 0;
  }

  function choisirMatiere(valeur) {
    etat.matiere = valeur;
    appliquer();
  }

  boutons.forEach(function (bouton) {
    bouton.addEventListener('click', function () {
      var valeur = bouton.getAttribute('data-valeur') || '';
      // Un clic sur la matière déjà active revient à « Toutes ».
      if (valeur !== '' && etat.matiere === valeur) valeur = '';
      choisirMatiere(valeur);
    });
  });

  if (reinitialiserVide) {
    reinitialiserVide.addEventListener('click', function () {
      choisirMatiere('');
      if (boutons[0]) {
        try { boutons[0].focus(); } catch (e) { boutons[0].focus(); }
      }
    });
  }

  window.addEventListener('beforeprint', function () {
    etatImpression = etat.matiere;
    etat.matiere = '';
    appliquer();
  });
  window.addEventListener('afterprint', function () {
    if (etatImpression !== null) {
      etat.matiere = etatImpression;
      etatImpression = null;
      appliquer();
    }
  });

  appliquer();
})();
