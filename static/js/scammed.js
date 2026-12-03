// Scammed? page: show the guidance for the selected scam type (all sections stay visible without JavaScript).
(function () {
    var cards = Array.prototype.slice.call(document.querySelectorAll(".scam-card"));
    var details = Array.prototype.slice.call(document.querySelectorAll(".scam-detail"));
    if (!cards.length) return;

    function select(id, scroll, push) {
        var found = false;
        details.forEach(function (d) {
            var on = d.id === id;
            d.hidden = !on;
            found = found || on;
        });
        cards.forEach(function (c) { c.setAttribute("aria-pressed", String(c.dataset.target === id)); });
        if (found && push) history.replaceState(null, "", "#" + id.replace("scam-", ""));
        if (found && scroll) document.getElementById(id).scrollIntoView({ behavior: "smooth", block: "start" });
        return found;
    }

    details.forEach(function (d) { d.hidden = true; });
    cards.forEach(function (c) {
        c.addEventListener("click", function () { select(c.dataset.target, true, true); });
    });

    function fromHash() {
        var hash = location.hash.replace("#", "");
        if (hash) select("scam-" + hash, true, false);
    }
    window.addEventListener("hashchange", fromHash);
    fromHash();
})();
