// En-tête fixé en haut (templates/base.html, frontend/scss/components/_navbar.scss).
// Marque l'en-tête data-scrolled="true" dès que la page a défilé, pour lui donner son fond flouté et son ombre.
// Un repère placé tout en haut du document est observé : pas d'écouteur de défilement.
// Sur un écran étroit, la pastille des liens défile : le lien de la page courante y est amené au centre.
(() => {
  const actif = document.querySelector(".app-nav__link.active");
  const piste = actif?.closest(".app-nav");
  if (piste && piste.scrollWidth > piste.clientWidth) {
    piste.scrollLeft = actif.offsetLeft - (piste.clientWidth - actif.offsetWidth) / 2;
  }

  const header = document.querySelector("[data-app-header]");
  const sentinel = document.querySelector("[data-header-sentinel]");
  if (!header || !sentinel || !("IntersectionObserver" in window)) return;

  new IntersectionObserver(([entry]) => {
    header.dataset.scrolled = String(!entry.isIntersecting);
  }).observe(sentinel);
})();
