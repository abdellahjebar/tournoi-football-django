// En-tête fixé en haut (templates/base.html, frontend/scss/components/_navbar.scss).
// Marque l'en-tête data-scrolled="true" dès que la page a défilé, pour lui donner son fond flouté et son ombre.
// Un repère placé tout en haut du document est observé : pas d'écouteur de défilement.
(() => {
  const header = document.querySelector("[data-app-header]");
  const sentinel = document.querySelector("[data-header-sentinel]");
  if (!header || !sentinel || !("IntersectionObserver" in window)) return;

  new IntersectionObserver(([entry]) => {
    header.dataset.scrolled = String(!entry.isIntersecting);
  }).observe(sentinel);
})();
