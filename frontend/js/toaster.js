// Notifications en bas à droite, à la manière de sonner : une pile repliée qui se déplie au survol
// ou au focus clavier, une fermeture automatique en pause pendant ce temps, le glissement vers la
// droite pour fermer, Alt+T pour atteindre les notifications et Échap pour fermer celle qui a le focus.
//
// Les notifications du serveur (messages Django) sont déjà dans la page : sans JavaScript elles
// restent affichées en colonne. Le script les réinsère une à une pour que les lecteurs d'écran les
// annoncent (role="status" ou role="alert" sur chaque notification).
//
// API : window.Toaster.afficher("Texte", "success" | "info" | "warning" | "danger").
// Déclencheur sans code : <button data-toaster-afficher="success" data-texte="Texte">.
(() => {
  "use strict";

  const VISIBLES = 3; // notifications montrées dans la pile
  const DECALAGE = 14; // px entre deux notifications repliées
  const ECART = 14; // px entre deux notifications dépliées
  const REDUCTION = 0.05; // réduction de taille par rang, repliée
  const SORTIE = 400; // ms, durée de l'animation de sortie
  const SEUIL_GLISSE = 45; // px de glissement pour fermer
  const VITESSE_GLISSE = 0.11; // px/ms : un geste vif ferme aussi
  const mouvementReduit = window.matchMedia("(prefers-reduced-motion: reduce)");

  function demarrer() {
    const region = document.querySelector("[data-toaster]");
    if (!region) return;
    const liste = region.querySelector(".toaster");
    const notifications = []; // la plus récente en premier
    let survol = false;
    let focusDedans = false;

    const depliee = () => survol || focusDedans;

    function disposer() {
      const ouverte = depliee();
      region.classList.toggle("is-expanded", ouverte);
      const devant = notifications[0];
      const hauteurDevant = devant ? devant.hauteur : 0;
      let cumul = 0;
      notifications.forEach((n, rang) => {
        const { el } = n;
        el.style.zIndex = String(notifications.length - rang);
        el.dataset.front = String(rang === 0);
        el.dataset.cache = String(rang >= VISIBLES);
        if (ouverte) {
          el.style.setProperty("--y", `${-cumul}px`);
          el.style.setProperty("--scale", "1");
          el.style.height = `${n.hauteur}px`;
        } else {
          el.style.setProperty("--y", `${-rang * DECALAGE}px`);
          el.style.setProperty("--scale", String(1 - rang * REDUCTION));
          el.style.height = `${rang === 0 ? n.hauteur : hauteurDevant}px`;
        }
        if (rang < VISIBLES) cumul += n.hauteur + ECART;
      });
      const nombre = Math.min(notifications.length, VISIBLES);
      region.style.height = !nombre ? "0px" : ouverte ? `${cumul - ECART}px` : `${hauteurDevant + (nombre - 1) * DECALAGE}px`;
    }

    // Minuteries : chaque notification garde son temps restant, en pause tant que la pile est
    // dépliée ou que l'onglet est caché.
    function lancer(n) {
      if (!n.duree || n.minuterie || n.fermee) return;
      n.debut = Date.now();
      n.minuterie = setTimeout(() => fermer(n), n.reste);
    }

    function suspendre(n) {
      if (!n.minuterie) return;
      clearTimeout(n.minuterie);
      n.minuterie = null;
      n.reste -= Date.now() - n.debut;
    }

    function synchroniser() {
      const enPause = depliee() || document.hidden;
      notifications.forEach((n) => (enPause ? suspendre(n) : lancer(n)));
    }

    function mesurer(n) {
      n.el.style.height = "";
      n.hauteur = n.el.offsetHeight;
    }

    function fermer(n, { glissee = false } = {}) {
      if (n.fermee) return;
      n.fermee = true;
      suspendre(n);
      const avaitLeFocus = n.el.contains(document.activeElement);
      n.el.dataset.state = glissee ? "swiped" : "leaving";
      notifications.splice(notifications.indexOf(n), 1);
      disposer();
      setTimeout(() => n.el.remove(), mouvementReduit.matches ? 0 : SORTIE);
      if (avaitLeFocus) {
        const suivante = notifications[0];
        const cible = suivante ? suivante.el.querySelector("[data-toaster-fermer]") : document.getElementById("contenu");
        cible?.focus();
      }
    }

    function glisser(n) {
      const { el } = n;
      el.addEventListener("pointerdown", (evenement) => {
        if (evenement.button !== 0 || evenement.target.closest("button, a")) return;
        const depart = evenement.clientX;
        const instant = Date.now();
        let ecart = 0;
        el.setPointerCapture(evenement.pointerId);
        el.dataset.swiping = "true";
        const bouger = (e) => {
          ecart = Math.max(0, e.clientX - depart);
          el.style.setProperty("--swipe", `${ecart}px`);
        };
        const lacher = () => {
          el.removeEventListener("pointermove", bouger);
          el.removeEventListener("pointerup", lacher);
          el.removeEventListener("pointercancel", lacher);
          delete el.dataset.swiping;
          const vitesse = ecart / Math.max(1, Date.now() - instant);
          if (ecart > SEUIL_GLISSE || vitesse > VITESSE_GLISSE) fermer(n, { glissee: true });
          else el.style.setProperty("--swipe", "0px");
        };
        el.addEventListener("pointermove", bouger);
        el.addEventListener("pointerup", lacher);
        el.addEventListener("pointercancel", lacher);
      });
    }

    function ajouter(el) {
      const duree = Number(el.dataset.duree || 0);
      const n = { el, duree, reste: duree, minuterie: null, fermee: false, hauteur: 0 };
      el.dataset.state = "entering";
      liste.prepend(el);
      mesurer(n);
      notifications.unshift(n);
      el.querySelector("[data-toaster-fermer]")?.addEventListener("click", () => fermer(n));
      glisser(n);
      disposer();
      // Deux images plus tard, pour que l'état d'entrée soit peint avant l'animation.
      requestAnimationFrame(() => requestAnimationFrame(() => (el.dataset.state = "visible")));
      synchroniser();
      return n;
    }

    function afficher(texte, niveau = "success") {
      const modele = region.querySelector(`template[data-modele="${niveau}"]`) || region.querySelector('template[data-modele="info"]');
      const el = modele.content.firstElementChild.cloneNode(true);
      el.querySelector(".toaster__message").textContent = texte;
      return ajouter(el);
    }

    // Survol et focus : la pile se déplie et les minuteries s'arrêtent.
    region.addEventListener("pointerenter", () => {
      survol = true;
      disposer();
      synchroniser();
    });
    region.addEventListener("pointerleave", () => {
      survol = false;
      disposer();
      synchroniser();
    });
    region.addEventListener("focusin", () => {
      focusDedans = true;
      disposer();
      synchroniser();
    });
    region.addEventListener("focusout", (evenement) => {
      if (region.contains(evenement.relatedTarget)) return;
      focusDedans = false;
      disposer();
      synchroniser();
    });
    region.addEventListener("keydown", (evenement) => {
      if (evenement.key !== "Escape") return;
      const n = notifications.find((x) => x.el.contains(document.activeElement));
      if (n) fermer(n);
    });
    document.addEventListener("keydown", (evenement) => {
      if (!evenement.altKey || evenement.code !== "KeyT") return;
      evenement.preventDefault();
      const devant = notifications[0];
      (devant ? devant.el.querySelector("[data-toaster-fermer]") : region).focus();
    });
    document.addEventListener("visibilitychange", synchroniser);
    window.addEventListener("resize", () => {
      notifications.forEach(mesurer);
      disposer();
    });
    document.addEventListener("click", (evenement) => {
      const bouton = evenement.target.closest("[data-toaster-afficher]");
      if (bouton) afficher(bouton.dataset.texte || "", bouton.dataset.toasterAfficher);
    });

    // Messages du serveur : retirés puis réinsérés, la plus ancienne d'abord, pour être annoncés.
    const duServeur = [...liste.children];
    duServeur.forEach((el) => el.remove());
    region.classList.add("is-ready");
    disposer();
    duServeur.forEach((el, rang) => setTimeout(() => ajouter(el), 100 + rang * 120));

    window.Toaster = { afficher };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarrer);
  else demarrer();
})();
