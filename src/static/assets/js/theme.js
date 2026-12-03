/* Sets the colour theme before first paint (loaded without defer to avoid a flash). */
(function () {
  var t = null;
  try { t = localStorage.getItem("ck-theme"); } catch (e) { /* storage blocked */ }
  if (t !== "light" && t !== "dark") {
    t = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.setAttribute("data-theme", t);
})();
