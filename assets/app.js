(() => {
  const estimator = document.querySelector("[data-estimator]");
  if (!estimator) return;

  const cards = [...estimator.querySelectorAll("[data-case]")];
  const fields = ["surface", "qualite", "annee", "garage"];
  const inputNames = { surface: "s", qualite: "q", annee: "y", garage: "g" };

  function updateEstimate() {
    const selected = Object.fromEntries(
      fields.map((field) => [field, estimator.querySelector(`input[name="${inputNames[field]}"]:checked`)?.id])
    );
    const match = cards.find((card) => {
      const values = JSON.parse(card.dataset.case);
      return fields.every((field) => values[field] === selected[field]);
    });

    cards.forEach((card) => {
      const visible = card === match;
      card.classList.toggle("is-visible", visible);
      card.setAttribute("aria-hidden", String(!visible));
    });
  }

  estimator.addEventListener("change", updateEstimate);
  updateEstimate();
})();
