/* Shared behaviour: i18n, header, reveal-on-scroll. Requires i18n.js first. */
(function () {
  const D = window.EFA_I18N;
  let L = '';
  try { L = new URLSearchParams(location.search).get('lang') || localStorage.getItem('efa-lang') || localStorage.getItem('pr-lang') || ''; } catch (e) {}
  if (!D[L]) { const n = (navigator.language || 'fr').slice(0, 2); L = D[n] ? n : 'fr'; }

  const t = (k) => (D[L] && D[L][k] != null) ? D[L][k] : (D.fr[k] != null ? D.fr[k] : k);
  const listeners = [];

  function apply() {
    document.documentElement.lang = L;
    document.querySelectorAll('[data-i]').forEach(el => { el.textContent = t(el.dataset.i); });
    document.querySelectorAll('[data-ih]').forEach(el => { el.innerHTML = t(el.dataset.ih); });
    document.querySelectorAll('[data-i-ph]').forEach(el => { el.placeholder = t(el.dataset.iPh); });
    document.querySelectorAll('[data-i-al]').forEach(el => { el.setAttribute('aria-label', t(el.dataset.iAl)); });
    const tt = document.querySelector('meta[name="efa-title"]');
    if (tt) document.title = t(tt.content);
    document.querySelectorAll('.lang button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lang === L)));
    listeners.forEach(fn => { try { fn(L); } catch (e) { console.error(e); } });
  }
  function setLang(l) {
    if (!D[l]) return;
    L = l;
    try { localStorage.setItem('efa-lang', l); localStorage.setItem('pr-lang', l); } catch (e) {}
    apply();
  }
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  window.EFA = { t, esc, setLang, lang: () => L, onLang: (fn) => { listeners.push(fn); fn(L); } };

  document.querySelectorAll('.lang button').forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang)));
  const burger = document.querySelector('.burger');
  const nav = document.querySelector('.nav');
  if (burger && nav) {
    burger.addEventListener('click', () => {
      const open = burger.getAttribute('aria-expanded') !== 'true';
      burger.setAttribute('aria-expanded', String(open));
      nav.classList.toggle('open', open);
    });
    nav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => { burger.setAttribute('aria-expanded', 'false'); nav.classList.remove('open'); }));
  }
  const yr = document.getElementById('yr');
  if (yr) yr.textContent = String(new Date().getFullYear());

  const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }) : null;
  window.EFA.reveal = (root) => (root || document).querySelectorAll('.rv:not(.in)').forEach(el => io ? io.observe(el) : el.classList.add('in'));
  apply();
  window.EFA.reveal();
})();
