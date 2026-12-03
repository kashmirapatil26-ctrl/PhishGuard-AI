// Fills the risk meter. (Width is set from JS so the page needs no inline styles.)
(function () {
    var fill = document.querySelector(".meter-fill");
    if (fill) fill.style.width = Math.max(0, Math.min(100, Number(fill.dataset.score) || 0)) + "%";
})();
