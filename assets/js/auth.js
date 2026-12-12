/* Register / login forms. */
(function () {
  const f = document.getElementById('f');
  if (!f) return;
  const msg = document.getElementById('msg');
  const go = document.getElementById('go');
  const isReg = !!document.getElementById('name');
  const params = new URLSearchParams(location.search);
  const next = (params.get('next') || (isReg ? 'invoice.html' : 'dashboard.html')).replace(/^[a-z]+:|\/\//gi, '');
  const show = (k, cls) => { msg.className = 'msg show ' + (cls || 'err'); msg.dataset.i = k; msg.textContent = EFA.t(k); };

  /* If already signed in, go straight on. */
  EFA_API.me().then(r => { if (r && r.user) location.href = (r.user.hasAccess ? 'dashboard.html' : next); }).catch(() => {});

  f.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = f.email.value.trim();
    const password = f.password.value;
    if (isReg && !f.name.value.trim()) return show('au_err_name');
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return show('au_err_email');
    if (password.length < 8) return show('au_err_pass');
    go.disabled = true;
    const label = go.innerHTML; go.textContent = EFA.t('au_wait');
    try {
      const body = isReg ? { name: f.name.value.trim(), email, password, lang: EFA.lang() } : { email, password };
      const r = await EFA_API.post(isReg ? '/auth/register' : '/auth/login', body, { redirect: false });
      location.href = (r && r.user && r.user.hasAccess) ? 'dashboard.html' : next;
    } catch (err) {
      if (err.offline) show('au_offline', 'info');
      else if (err.status === 401) show('au_err_creds');
      else if (err.status === 409) show('au_err_exists');
      else if (err.status === 429) show('au_err_rate');
      else show('au_err_generic');
    } finally { go.disabled = false; go.innerHTML = label; }
  });
})();
