(() => {
  const menu = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".site-nav");
  menu?.addEventListener("click", () => {
    const open = menu.getAttribute("aria-expanded") !== "true";
    menu.setAttribute("aria-expanded", String(open));
    menu.textContent = open ? "Close" : "Menu";
    nav?.classList.toggle("open", open);
  });
  nav?.querySelectorAll("a").forEach(link => link.addEventListener("click", () => {
    nav.classList.remove("open");
    menu?.setAttribute("aria-expanded", "false");
    if (menu) menu.textContent = "Menu";
  }));
  const count = Number(localStorage.getItem("luma-bag-count") || 0);
  function paintCount(value) {
    document.querySelectorAll(".bag-count").forEach(node => { node.textContent = String(value); });
  }
  paintCount(count);
  document.querySelectorAll("[data-add]").forEach(button => button.addEventListener("click", () => {
    const next = Number(localStorage.getItem("luma-bag-count") || 0) + 1;
    localStorage.setItem("luma-bag-count", String(next));
    paintCount(next);
    const original = button.textContent;
    button.textContent = "Added ✓";
    window.setTimeout(() => { button.textContent = original; }, 1300);
  }));
  document.querySelectorAll(".newsletter-form").forEach(form => form.addEventListener("submit", event => {
    event.preventDefault();
    form.nextElementSibling.textContent = "Thank you. Connect this form to your email platform to collect subscribers.";
    form.reset();
  }));
  document.getElementById("contact-form")?.addEventListener("submit", event => {
    event.preventDefault();
    const form = event.currentTarget;
    const note = form.querySelector(".form-note");
    if (note) note.textContent = "Thanks for your message. Connect this form to your support inbox or backend to receive enquiries.";
    form.reset();
  });
})();
