/* Paiement : copie de l'adresse, e-mail pré-rempli, barre de paiement collante. */
(function () {
  const EMAIL = 'elite.financial.academy.blynx@gmail.com';
  const $ = (id) => document.getElementById(id);
  const cp = $('cpAddr'), mail = $('mailBtn');
  EFA.onLang(() => {
    if (mail) mail.href = 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(EFA.t('subj')) + '&body=' + encodeURIComponent(EFA.t('body'));
  });
  if (cp) cp.addEventListener('click', async () => {
    const lab = cp.querySelector('span');
    try { await navigator.clipboard.writeText($('addr').textContent.trim()); lab.textContent = EFA.t('copied'); setTimeout(() => { lab.textContent = EFA.t('copy'); }, 1600); } catch (e) {}
  });
  const bar = $('paybar'), hero = document.querySelector('.hero'), pay = $('pay');
  if (!bar || !hero || !pay || !('IntersectionObserver' in window)) return;
  let past = false, inPay = false;
  const upd = () => { const on = past && !inPay; bar.classList.toggle('on', on); bar.setAttribute('aria-hidden', String(!on)); bar.querySelector('a').tabIndex = on ? 0 : -1; };
  new IntersectionObserver(([e]) => { past = !e.isIntersecting && e.boundingClientRect.top < 0; upd(); }).observe(hero);
  new IntersectionObserver(([e]) => { inPay = e.isIntersecting; upd(); }, { threshold: 0.1 }).observe(pay);
})();
