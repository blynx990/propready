/* Catalogue: render from /api/catalog, falling back to the embedded data. */
(function () {
  const root = document.getElementById('catalog');
  let data = window.EFA_CATALOG;
  const esc = EFA.esc;
  function render(L) {
    const t = EFA.t;
    const tt = (o, k) => o[k + '_' + L] || o[k + '_fr'] || o[k] || '';
    root.innerHTML = data.divisions.map(d => `
      <div class="cat-div">
        <div class="eyebrow">${esc(t('ca_div'))} ${esc(d.number)}</div>
        <h2>${esc(tt(d, 'title'))}</h2>
        ${d.academies.map(a => {
          const avail = a.modules.filter(m => m.available).length;
          return `<div class="cat-acad rv" id="a${esc(a.id)}">
            <div><span class="num">${String(a.id).padStart(2, '0')}</span><h3>${esc(tt(a, 'title'))}</h3>
              <p>${esc(t('ca_desc_' + a.id))}</p>
              <span class="small">${a.modules.length} ${esc(t('ca_mod'))}${avail ? ' · ' + avail + ' ' + esc(t('st_on')).toLowerCase() : ''}</span></div>
            <ol class="mods">${a.modules.map(m => `<li><span class="n">${String(m.number).padStart(2, '0')}</span><span class="t">${esc(tt(m, 'title'))}</span>${m.available ? `<a class="tag on" href="lesson.html?id=${encodeURIComponent(m.id)}">${esc(t('st_on'))}</a>` : `<span class="tag">${esc(t('st_soon'))}</span>`}</li>`).join('')}</ol>
          </div>`;
        }).join('')}
      </div>`).join('');
    EFA.reveal(root);
    if (location.hash) { const el = document.querySelector(location.hash); if (el) el.scrollIntoView(); }
  }
  EFA.onLang(render);
})();
