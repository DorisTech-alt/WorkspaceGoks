(() => {
  const eventDate = new Date("2027-06-20T15:00:00+01:00");
  const fields = ["days", "hours", "minutes", "seconds"];
  function updateCountdown() {
    const remaining = Math.max(0, eventDate.getTime() - Date.now());
    const values = [
      Math.floor(remaining / 86400000),
      Math.floor(remaining / 3600000) % 24,
      Math.floor(remaining / 60000) % 60,
      Math.floor(remaining / 1000) % 60
    ];
    fields.forEach((id, index) => {
      const node = document.getElementById(id);
      if (node) node.textContent = String(values[index]).padStart(2, "0");
    });
  }
  updateCountdown();
  window.setInterval(updateCountdown, 1000);
  const form = document.getElementById("rsvp-form");
  form?.addEventListener("submit", event => {
    event.preventDefault();
    const data = new FormData(form);
    const message = document.getElementById("form-message");
    if (message) message.textContent = "Thank you, " + data.get("name") + ". Your RSVP is ready. Connect this form to an email or booking service to receive responses.";
    form.reset();
  });
})();
