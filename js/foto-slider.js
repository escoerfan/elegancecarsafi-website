/* Foto-Slider (data-foto-slider): blättert alle 4 Sekunden weiter, solange er sichtbar ist.
   Maus: Position über dem Foto wählt das Bild (links = erstes, rechts = letztes).
   Handy: wischen. Striche unten: antippen, danach läuft er nicht mehr von selbst. */
(function () {
  'use strict';
  var PAUSE = 4000;
  var calm = window.matchMedia('(prefers-reduced-motion: reduce)');

  document.querySelectorAll('[data-foto-slider]').forEach(function (box) {
    var track = box.querySelector('.foto-slider__track');
    var imgs = track.querySelectorAll('img');
    var dots = box.querySelectorAll('.foto-slider__nav button');
    var count = imgs.length;
    var index = 0, timer = null, visible = false, held = false, stopped = false;

    function show(i) {
      index = (i + count) % count;
      track.style.transform = 'translateX(' + (-100 * index) + '%)';
      dots.forEach(function (d, n) {
        if (n === index) d.setAttribute('aria-current', 'true');
        else d.removeAttribute('aria-current');
      });
    }

    function plan() {
      clearInterval(timer);
      timer = null;
      if (visible && !held && !stopped && !calm.matches) {
        timer = setInterval(function () { show(index + 1); }, PAUSE);
      }
    }

    // Fotos 2 bis 4 erst laden, wenn der Slider in die Nähe kommt
    var near = new IntersectionObserver(function (e) {
      if (!e.some(function (x) { return x.isIntersecting; })) return;
      imgs.forEach(function (img) { img.loading = 'eager'; });
      near.disconnect();
    }, { rootMargin: '400px' });
    near.observe(box);

    new IntersectionObserver(function (e) {
      visible = e[e.length - 1].isIntersecting;
      plan();
    }, { threshold: 0.4 }).observe(box);

    box.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse') return;
      if (!held) { held = true; plan(); }
      var r = box.getBoundingClientRect();
      var i = Math.min(count - 1, Math.max(0, Math.floor((e.clientX - r.left) / r.width * count)));
      if (i !== index) show(i);
    });
    box.addEventListener('pointerleave', function (e) {
      if (e.pointerType === 'mouse') { held = false; plan(); }
    });
    box.addEventListener('focusin', function () { held = true; plan(); });
    box.addEventListener('focusout', function () { held = false; plan(); });

    dots.forEach(function (d, n) {
      d.addEventListener('click', function () { stopped = true; show(n); plan(); });
    });

    var x0 = 0, y0 = 0;
    box.addEventListener('touchstart', function (e) {
      x0 = e.touches[0].clientX; y0 = e.touches[0].clientY;
    }, { passive: true });
    box.addEventListener('touchend', function (e) {
      var dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      if (Math.abs(dx) < 40 || Math.abs(dx) < Math.abs(dy)) return;
      stopped = true;
      show(dx < 0 ? Math.min(count - 1, index + 1) : Math.max(0, index - 1));
      plan();
    }, { passive: true });
  });
})();
