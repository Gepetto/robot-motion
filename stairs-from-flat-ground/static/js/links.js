// Links of the buttons of the page. A button with an empty link stays greyed out.
// Fill in the values below when the resources are online.
const LINKS = {
  paper:   "static/paper/stairs-from-flat-ground.pdf",   // copy of the paper (workshop.pdf of super-blink-mimic-paper)
  arxiv:   "",   // e.g. "https://arxiv.org/abs/XXXX.XXXXX"
  video:   "#video",
  code:    "",   // e.g. "https://github.com/<organization>/<repository>"
};

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-link]").forEach((a) => {
    const url = LINKS[a.dataset.link];
    if (!url) { a.title = "Coming soon"; return; }
    a.href = url;
    if (/^https?:/.test(url) || /\.pdf$/.test(url)) { a.target = "_blank"; a.rel = "noopener"; }
  });
});
