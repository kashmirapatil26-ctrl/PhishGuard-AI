// Runs in <head> before the page paints. It only tags the page so CSS knows JavaScript is available
// (the Home animation needs it) and whether the visitor prefers reduced motion.
(function () {
    var root = document.documentElement;
    root.classList.add("js");
    try {
        if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            root.classList.add("reduce-motion");
        }
    } catch (e) { /* ignore */ }
})();
