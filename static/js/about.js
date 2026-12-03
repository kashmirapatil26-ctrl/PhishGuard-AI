// About page: expandable feature cards and tabs. Without JavaScript everything stays visible.
(function () {
    // ---------- feature cards: one open at a time, click again to close ----------
    var cards = Array.prototype.slice.call(document.querySelectorAll(".feature"));
    var details = Array.prototype.slice.call(document.querySelectorAll(".feature-detail"));
    if (cards.length) {
        function openCard(id) {
            cards.forEach(function (c) {
                var on = c.dataset.target === id;
                c.setAttribute("aria-expanded", String(on));
                c.querySelector(".hint").textContent = on ? "Tap to close" : "Tap to read more";
            });
            details.forEach(function (d) { d.hidden = d.id !== id; });
        }
        details.forEach(function (d) { d.hidden = true; });
        cards.forEach(function (c) {
            c.addEventListener("click", function () {
                var open = c.getAttribute("aria-expanded") === "true";
                openCard(open ? null : c.dataset.target);
            });
        });
    }

    // ---------- tabs ----------
    var tabs = Array.prototype.slice.call(document.querySelectorAll(".about-tab"));
    var panels = Array.prototype.slice.call(document.querySelectorAll(".tab-panel"));
    if (!tabs.length) return;

    function select(tab, focus) {
        tabs.forEach(function (t) {
            var on = t === tab;
            t.setAttribute("aria-selected", String(on));
            t.tabIndex = on ? 0 : -1;
        });
        panels.forEach(function (p) { p.hidden = p.id !== tab.getAttribute("aria-controls"); });
        if (focus) tab.focus();
    }
    tabs.forEach(function (t, i) {
        t.addEventListener("click", function () { select(t, false); });
        t.addEventListener("keydown", function (e) {
            var next = null;
            if (e.key === "ArrowRight") next = tabs[(i + 1) % tabs.length];
            else if (e.key === "ArrowLeft") next = tabs[(i - 1 + tabs.length) % tabs.length];
            else if (e.key === "Home") next = tabs[0];
            else if (e.key === "End") next = tabs[tabs.length - 1];
            if (next) { e.preventDefault(); select(next, true); }
        });
    });
})();
