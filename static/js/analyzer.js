// Analyzer page: switching analyzers, dynamic button label, and one common "Try Example" button.
(function () {
    var form = document.getElementById("analyze-form");
    if (!form) return;

    var cfg = JSON.parse(document.getElementById("analyzer-config").textContent);
    var examples = JSON.parse(document.getElementById("examples-data").textContent);
    var tabs = Array.prototype.slice.call(document.querySelectorAll("#tabs .tab"));
    var groups = Array.prototype.slice.call(form.querySelectorAll(".group"));
    var typeField = document.getElementById("type-field");
    var button = document.getElementById("analyze-btn");
    var note = document.getElementById("example-note");
    var clientError = document.getElementById("client-error");
    var serverError = document.getElementById("server-error");
    var fileInput = document.getElementById("qr-file");
    var kind = cfg.initial;
    var MAX_BYTES = 4 * 1024 * 1024;

    // ---------- switching analyzers ----------
    function show(next, pushState) {
        kind = next;
        tabs.forEach(function (t) {
            if (t.dataset.kind === kind) t.setAttribute("aria-current", "true");
            else t.removeAttribute("aria-current");
        });
        groups.forEach(function (g) {
            var on = g.dataset.kind === kind;
            g.hidden = !on;
            g.disabled = !on;            // disabled fields are neither validated nor submitted
        });
        typeField.value = kind;
        form.action = kind === "qr" ? "/qr" : "/analyze";
        button.textContent = cfg.labels[kind];
        note.textContent = "";
        clientError.hidden = true;
        if (serverError) serverError.hidden = true;
        if (pushState) history.replaceState(null, "", "?type=" + kind);
    }
    tabs.forEach(function (t) {
        t.addEventListener("click", function (e) {
            e.preventDefault();
            show(t.dataset.kind, true);
        });
    });
    show(kind, false);

    // ---------- Try Example: shuffle-bag, so nothing repeats until all have been shown ----------
    var bags = {}, last = {}, shown = {};
    function shuffle(a) {
        for (var i = a.length - 1; i > 0; i--) {
            var j = Math.floor(Math.random() * (i + 1));
            var t = a[i]; a[i] = a[j]; a[j] = t;
        }
        return a;
    }
    function nextIndex(k) {
        var n = examples[k].length;
        if (!bags[k] || !bags[k].length) {
            bags[k] = shuffle(Array.from({ length: n }, function (_, i) { return i; }));
            if (n > 1 && bags[k][bags[k].length - 1] === last[k]) bags[k].unshift(bags[k].pop());  // never repeat back-to-back
            shown[k] = 0;
        }
        var idx = bags[k].pop();
        last[k] = idx;
        shown[k] += 1;
        return idx;
    }

    function setValue(id, value) {
        var el = document.getElementById(id);
        el.value = value;
        return el;
    }

    function loadQr(item) {
        return fetch(item.image).then(function (r) { return r.blob(); }).then(function (blob) {
            var file = new File([blob], item.name, { type: "image/png" });
            var dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;
            showPreview(file);
        });
    }

    document.getElementById("try-example").addEventListener("click", function () {
        var k = kind;
        var idx = nextIndex(k);
        var item = examples[k][idx];
        clientError.hidden = true;

        if (k === "url") setValue("url-text", item.text).focus();
        else if (k === "sms") setValue("sms-text", item.text).focus();
        else if (k === "email") {
            setValue("email-sender", item.sender);
            setValue("email-subject", item.subject);
            setValue("email-text", item.body).focus();
        } else {
            loadQr(item).catch(function () {
                note.textContent = "The sample QR image could not be loaded. Upload your own image instead.";
            });
        }
        if (k !== "qr") {
            note.textContent = "Example " + shown[k] + " of " + examples[k].length + " loaded. Edit it if you like, then press " + cfg.labels[k] + ".";
        }
    });
    // for QR the note is set once the image has loaded
    function qrNote() { note.textContent = "Example " + shown.qr + " of " + examples.qr.length + " loaded. Press " + cfg.labels.qr + " to scan it."; }

    // ---------- QR preview and checks ----------
    var preview = document.getElementById("qr-preview");
    var previewImg = document.getElementById("qr-preview-img");
    var previewName = document.getElementById("qr-preview-name");
    var previewNote = document.getElementById("qr-preview-note");
    var objectUrl = null;

    function fileProblem(file) {
        var okType = /\.(png|jpe?g)$/i.test(file.name) && /^image\/(png|jpeg)$/.test(file.type || "image/png");
        if (!okType) return "Unsupported file type. Upload a PNG, JPG or JPEG image.";
        if (file.size > MAX_BYTES) return "That image is larger than 4 MB. Upload a smaller file.";
        if (file.size === 0) return "The selected file is empty.";
        return null;
    }
    function showPreview(file) {
        if (objectUrl) URL.revokeObjectURL(objectUrl);
        objectUrl = URL.createObjectURL(file);
        previewImg.src = objectUrl;
        previewName.textContent = file.name;
        previewNote.textContent = Math.max(1, Math.round(file.size / 1024)) + " KB";
        preview.hidden = false;
        if (kind === "qr" && file.name.indexOf("qr_") === 0 && shown.qr) qrNote();
    }
    if (fileInput) {
        fileInput.addEventListener("change", function () {
            clientError.hidden = true;
            var file = fileInput.files[0];
            if (!file) { preview.hidden = true; return; }
            var problem = fileProblem(file);
            if (problem) {
                clientError.textContent = problem;
                clientError.hidden = false;
                fileInput.value = "";
                preview.hidden = true;
                return;
            }
            note.textContent = "";
            showPreview(file);
        });
    }

    // ---------- submit ----------
    form.addEventListener("submit", function (e) {
        if (kind === "qr" && fileInput.files[0]) {
            var problem = fileProblem(fileInput.files[0]);
            if (problem) {
                e.preventDefault();
                clientError.textContent = problem;
                clientError.hidden = false;
                return;
            }
        }
        button.disabled = true;
        button.textContent = "Analyzing...";
    });
    window.addEventListener("pageshow", function () {      // back button: re-enable the button
        button.disabled = false;
        button.textContent = cfg.labels[kind];
    });
})();
