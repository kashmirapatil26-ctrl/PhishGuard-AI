// Home page: cinematic "breach screen". Everything here is a simulated visual effect.
//   Phase 1: alert windows pop in one after another (about 6 seconds)
//   Phase 2: they stay where they are, but dim and blur into the background
//   Phase 3: the tagline emerges sharp and bright over them
// Each visit to Home is a fresh page load, so it replays on every return. pageshow covers the back button.
(function () {
    var stage = document.getElementById("stage");
    if (!stage) return;
    var alerts = Array.prototype.slice.call(stage.querySelectorAll(".sec-alert"));
    var skipBtn = document.getElementById("skip-anim");
    var timers = [];
    var reduce = document.documentElement.classList.contains("reduce-motion");

    var START = 350;       // first alert
    var GAP = 400;         // between alerts: 14 alerts finish at about 5.5 s
    var SETTLE_DELAY = 700;
    var TAGLINE_DELAY = 500;

    function later(fn, ms) { timers.push(setTimeout(fn, ms)); }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }

    function reset() {
        clearTimers();
        stage.classList.remove("playing", "settled", "tagline-on", "done");
        alerts.forEach(function (a) { a.classList.remove("in", "glitch"); });
        skipBtn.hidden = false;
    }

    function finishNow() {
        clearTimers();
        alerts.forEach(function (a) { a.classList.add("in"); });
        stage.classList.add("playing", "settled", "tagline-on", "done");
        skipBtn.hidden = true;
    }

    function play() {
        reset();
        if (reduce) { finishNow(); return; }
        stage.classList.add("playing");
        alerts.forEach(function (a, i) {
            later(function () {
                a.classList.add("in");
                if (i % 3 === 1) later(function () { a.classList.add("glitch"); }, 650);   // a brief jitter on some
            }, START + i * GAP);
        });
        var last = START + (alerts.length - 1) * GAP;
        later(function () { stage.classList.add("settled"); }, last + SETTLE_DELAY);
        later(function () {
            stage.classList.add("tagline-on");
            stage.classList.add("done");
            skipBtn.hidden = true;
        }, last + SETTLE_DELAY + TAGLINE_DELAY);
    }

    skipBtn.addEventListener("click", finishNow);
    window.addEventListener("pageshow", function (e) { if (e.persisted) play(); });
    window.addEventListener("pagehide", clearTimers);
    play();
})();
