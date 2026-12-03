// Quiz UI. Questions come from /api/quiz/start already selected and shuffled by the server
// (analyzer/quiz_questions.py). Progress and score live only in this page's memory.
(function () {
    var $ = function (id) { return document.getElementById(id); };
    var setup = $("quiz-setup"), play = $("quiz-play"), results = $("quiz-results"), errorBox = $("quiz-error");
    var startBtn = $("start-btn"), startHint = $("start-hint"), picker = $("level-picker");
    var action = $("q-action"), hint = $("q-hint"), optionsBox = $("q-options"), feedback = $("q-feedback");
    var bar = $("q-progress").querySelector("i");

    var questions = [], index = 0, score = 0, difficulty = "mixed", selected = null, confirmed = false;
    var LABEL = { easy: "Easy", medium: "Medium", hard: "Hard", mixed: "Mixed" };
    var LETTERS = ["A", "B", "C", "D"];

    function show(section) {
        [setup, play, results].forEach(function (s) { s.hidden = s !== section; });
        window.scrollTo({ top: 0 });
    }
    function fail(message) { errorBox.textContent = message; errorBox.hidden = false; }
    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined) e.textContent = text;
        return e;
    }

    // ---------- difficulty ----------
    picker.addEventListener("change", function (e) {
        difficulty = e.target.value;
        startBtn.disabled = false;
        startHint.textContent = LABEL[difficulty] + " selected.";
    });

    // Recently shown question ids live in this browser (localStorage) so the next set avoids them.
    var STORE_KEY = "phishguard_quiz_recent";
    function loadRecent() {
        try {
            var list = JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
            return Array.isArray(list) ? list.filter(function (n) { return Number.isInteger(n); }).slice(-60) : [];
        } catch (e) { return []; }
    }
    function saveRecent(ids) {
        try {
            var kept = loadRecent().filter(function (n) { return ids.indexOf(n) === -1; }).concat(ids).slice(-60);
            localStorage.setItem(STORE_KEY, JSON.stringify(kept));
        } catch (e) { /* storage blocked: the server's session cookie still avoids repeats */ }
    }

    function startQuiz() {
        errorBox.hidden = true;
        startBtn.disabled = true;
        var recent = loadRecent();
        var url = "/api/quiz/start?difficulty=" + encodeURIComponent(difficulty) +
                  (recent.length ? "&recent=" + recent.join(",") : "");
        fetch(url, { cache: "no-store" })
            .then(function (r) { if (!r.ok) throw new Error("bad response"); return r.json(); })
            .then(function (data) {
                questions = data.questions;
                if (!questions || !questions.length) throw new Error("no questions");
                saveRecent(questions.map(function (q) { return q.id; }));
                index = 0; score = 0;
                $("q-progress").setAttribute("aria-valuemax", questions.length);
                show(play);
                showQuestion();
            })
            .catch(function () { fail("The quiz could not be loaded. Check that the app is running, then try again."); show(setup); })
            .finally(function () { startBtn.disabled = false; });
    }
    startBtn.addEventListener("click", startQuiz);
    $("again-btn").addEventListener("click", startQuiz);          // same difficulty, fresh questions
    $("change-btn").addEventListener("click", function () { errorBox.hidden = true; show(setup); });

    // ---------- one question at a time ----------
    function setProgress(done) {
        bar.style.width = (done / questions.length * 100) + "%";
        $("q-progress").setAttribute("aria-valuenow", done);
    }

    function showQuestion() {
        var q = questions[index];
        selected = null; confirmed = false;
        $("q-count").textContent = "Question " + (index + 1) + " of " + questions.length;
        $("q-meta").textContent = q.topic + (difficulty === "mixed" ? " (" + LABEL[q.difficulty] + ")" : "");
        $("q-text").textContent = q.question;
        setProgress(index);
        feedback.hidden = true; feedback.replaceChildren();
        optionsBox.replaceChildren();
        q.options.forEach(function (text, i) {
            var b = el("button", "option");
            b.type = "button";
            b.setAttribute("role", "radio");
            b.setAttribute("aria-checked", "false");
            b.append(el("span", "letter", LETTERS[i]), el("span", "", text));
            b.addEventListener("click", function () { choose(i); });
            optionsBox.append(b);
        });
        action.textContent = "Confirm answer";
        action.disabled = true;
        hint.textContent = "Select an answer to continue. You can change it before confirming.";
        optionsBox.querySelector(".option").focus({ preventScroll: true });
    }

    function choose(i) {
        if (confirmed) return;
        selected = i;
        Array.prototype.forEach.call(optionsBox.children, function (b, j) {
            b.setAttribute("aria-checked", String(j === i));     // no right/wrong shown yet
        });
        action.disabled = false;
        hint.textContent = "Answer selected. Press Confirm answer when you are ready.";
    }

    function confirmAnswer() {
        var q = questions[index];
        confirmed = true;
        var right = selected === q.answer;
        if (right) score++;
        Array.prototype.forEach.call(optionsBox.children, function (b, j) {
            b.disabled = true;
            if (j === q.answer) b.classList.add("right");
            else if (j === selected) b.classList.add("wrong");
        });
        feedback.className = "feedback " + (right ? "right" : "wrong");
        feedback.replaceChildren(el("strong", "", right ? "Correct. " : "Not quite. "), document.createTextNode(q.explanation));
        feedback.hidden = false;
        var last = index === questions.length - 1;
        action.textContent = last ? "See results" : "Next question";
        hint.textContent = "";
        setProgress(index + 1);
        action.focus();
    }

    action.addEventListener("click", function () {
        if (!confirmed) { if (selected !== null) confirmAnswer(); return; }
        index++;
        if (index >= questions.length) showResults(); else showQuestion();
    });

    // ---------- results ----------
    function showResults() {
        var total = questions.length, pct = Math.round(score / total * 100);
        $("r-score").textContent = score + " / " + total;
        $("r-attempted").textContent = total;
        $("r-correct").textContent = score;
        $("r-incorrect").textContent = total - score;
        $("r-percent").textContent = pct + "%";
        $("r-difficulty").textContent = LABEL[difficulty];
        $("r-message").textContent = pct >= 80 ? "Excellent work! You have strong phishing awareness."
            : pct >= 50 ? "Good effort! Keep learning to improve your online safety."
            : "Keep practicing! Learn to recognize suspicious messages and links.";
        show(results);
        $("again-btn").focus();
    }
})();
