// RingMouse LP — main.js
// スクロール連動のフェードイン表示（IntersectionObserver）

(function () {
  "use strict";

  var targets = document.querySelectorAll(".reveal");

  if (!("IntersectionObserver" in window)) {
    // 非対応環境では即時表示
    targets.forEach(function (el) {
      el.classList.add("is-visible");
    });
    return;
  }

  var observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { rootMargin: "0px 0px -10% 0px", threshold: 0.1 }
  );

  targets.forEach(function (el) {
    observer.observe(el);
  });
})();