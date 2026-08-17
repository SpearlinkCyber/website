(() => {
  const viewport = document.querySelector("[data-research-carousel]");
  const previous = document.querySelector("[data-research-previous]");
  const next = document.querySelector("[data-research-next]");

  if (!viewport || !previous || !next) return;

  const articles = Array.from(viewport.querySelectorAll("article"));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let activeIndex = 0;
  let scrollTimer;

  const visibleArticles = () => {
    if (!articles.length) return 0;
    return Math.max(1, Math.round(viewport.clientWidth / articles[0].getBoundingClientRect().width));
  };

  const maximumIndex = () => Math.max(0, articles.length - visibleArticles());

  const updateControls = () => {
    activeIndex = Math.min(activeIndex, maximumIndex());
    previous.disabled = activeIndex === 0;
    next.disabled = activeIndex === maximumIndex();
  };

  const scrollToArticle = (index, behaviour = "smooth") => {
    activeIndex = Math.max(0, Math.min(index, maximumIndex()));
    viewport.scrollTo({
      left: articles[activeIndex].offsetLeft,
      behavior: reduceMotion.matches ? "auto" : behaviour,
    });
    updateControls();
  };

  previous.addEventListener("click", () => scrollToArticle(activeIndex - 1));
  next.addEventListener("click", () => scrollToArticle(activeIndex + 1));

  viewport.addEventListener("keydown", (event) => {
    if (event.target !== viewport) return;
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      scrollToArticle(activeIndex - 1);
    }
    if (event.key === "ArrowRight") {
      event.preventDefault();
      scrollToArticle(activeIndex + 1);
    }
  });

  viewport.addEventListener("scroll", () => {
    window.clearTimeout(scrollTimer);
    scrollTimer = window.setTimeout(() => {
      const articleWidth = articles[0].getBoundingClientRect().width;
      activeIndex = Math.max(0, Math.min(Math.round(viewport.scrollLeft / articleWidth), maximumIndex()));
      updateControls();
    }, 80);
  }, { passive: true });

  window.addEventListener("resize", () => scrollToArticle(activeIndex, "auto"));
  updateControls();
})();
