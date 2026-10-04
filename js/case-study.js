(function () {
  'use strict';

  // Highlight the "on this page" chip for the section currently in view.
  document.addEventListener('DOMContentLoaded', function () {
    var links = document.querySelectorAll('.cs-toc a[href^="#"]');
    if (!links.length || !('IntersectionObserver' in window)) return;

    var byId = {};
    for (var i = 0; i < links.length; i++) {
      byId[links[i].getAttribute('href').slice(1)] = links[i];
    }

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        for (var id in byId) byId[id].classList.remove('active');
        var link = byId[entry.target.id];
        if (link) link.classList.add('active');
      });
    }, { rootMargin: '-30% 0px -60% 0px' });

    for (var id in byId) {
      var section = document.getElementById(id);
      if (section) observer.observe(section);
    }
  });
})();
