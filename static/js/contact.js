// Contact page: copies the email address. The success message appears only after the copy really worked.
(function () {
    var btn = document.getElementById("copy-email");
    var status = document.getElementById("copy-status");
    if (!btn) return;

    function show(ok, text) {
        status.textContent = text;
        status.className = "copy-status " + (ok ? "ok" : "fail");
    }

    function legacyCopy(text) {            // for browsers or pages without the Clipboard API
        var area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.className = "sr-only";
        document.body.appendChild(area);
        area.select();
        var ok = false;
        try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        area.remove();
        return ok;
    }

    btn.addEventListener("click", function () {
        var email = btn.dataset.email;
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(email).then(
                function () { show(true, "Email address copied."); },
                function () {
                    if (legacyCopy(email)) show(true, "Email address copied.");
                    else show(false, "Could not copy automatically. Select the address above and copy it manually.");
                });
        } else if (legacyCopy(email)) {
            show(true, "Email address copied.");
        } else {
            show(false, "Could not copy automatically. Select the address above and copy it manually.");
        }
    });
})();
