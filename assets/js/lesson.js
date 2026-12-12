/* Lesson renderer for the module JSON format (see SPEC). */
(function () {
  const esc = EFA.esc, t = EFA.t;
  const $ = (id) => document.getElementById(id);
  const qs = new URLSearchParams(location.search);
  const id = (qs.get('id') || '').replace(/[^a-z0-9-]/gi, '');
  const demo = true; /* site statique : seule la leçon de démonstration est publiée */
  let data = null, answers = {}, simChoice = null, submitted = false;
  let progress = {};
  try { progress = JSON.parse(localStorage.getItem('efa-progress') || '{}') || {}; } catch (e) {}

  const media = (src) => !src ? '' : demo ? 'assets/demo/' + src.replace(/^media\//, '') : EFA_API.contentUrl('modules/' + id + '/' + src);

  async function load(L) {
    if (demo) {
      const r = await fetch('assets/demo/lesson-demo-' + L + '.json');
      if (!r.ok) throw new Error('demo');
      return r.json();
    }
    const url = EFA_API.contentUrl('modules/' + id + '/' + L + '.json');
    const r = await fetch(url, { credentials: 'same-origin' });
    if (r.status === 401) { location.href = 'login.html?next=' + encodeURIComponent('lesson.html?id=' + id); throw new Error('auth'); }
    if (r.status === 402 || r.status === 403) { const e = new Error('locked'); e.locked = true; throw e; }
    if (!r.ok || !(r.headers.get('content-type') || '').includes('json')) throw new Error('load');
    return r.json();
  }

  function part(n, key, inner, anchor) {
    return `<section class="part rv" id="${anchor}"><div class="part-hd"><span class="num">0${n}</span><h2>${esc(t(key))}</h2></div>${inner}</section>`;
  }
  function figure(f) {
    return f && f.src ? `<figure><img src="${esc(media(f.src))}" alt="${esc(f.caption || '')}" loading="lazy">${f.caption ? `<figcaption>${esc(f.caption)}</figcaption>` : ''}</figure>` : '';
  }

  function render() {
    const d = data;
    $('crumbs').textContent = d.crumbs || [d.division === 'broker' ? 'Broker' : 'Prop Firm', 'Academy ' + String(d.academy).padStart(2, '0'), 'Module ' + String(d.number).padStart(2, '0')].join(' · ');
    $('ltitle').textContent = d.title;
    $('lsub').textContent = d.subtitle || '';
    $('lmeta').innerHTML = [d.duration && `<span class="tag">${esc(t('ls_dur'))} · ${esc(d.duration)}</span>`, d.level && `<span class="tag on">${esc(t('ls_level'))} · ${esc(d.level)}</span>`, demo && `<span class="tag">${esc(t('ls_demo'))}</span>`].filter(Boolean).join('');
    document.title = d.title + ' — The Elite Finance Academy';

    const parts = [];
    const toc = [];
    const add = (key, anchor, html) => { parts.push(part(parts.length + 1, key, html, anchor)); toc.push([key, anchor]); };

    const v = d.video || {};
    const chapters = (v.chapters || []).map(c => `<button type="button" data-t="${Number(c.t) || 0}">${esc(fmt(c.t))} · ${esc(c.label)}</button>`).join('');
    const videoHtml = v.src ? `<div class="video-box"><video id="vid" controls preload="metadata" playsinline ${v.poster ? `poster="${esc(media(v.poster))}"` : ''} src="${esc(media(v.src))}"></video></div>`
      : `<div class="video-box"><div class="video-ph"><div><img src="assets/img/logo-mark.svg" alt="" width="72" height="72" class="ph-mark"><p>${esc(t('ls_novideo'))}</p></div></div></div>`;
    const obj = (d.objectives || []).length ? `<h3 class="mt">${esc(t('ls_obj'))}</h3><ul class="list">${d.objectives.map(o => `<li>${esc(o)}</li>`).join('')}</ul>` : '';
    add('ls_p1', 'p1', videoHtml + (chapters ? `<div class="chap" aria-label="${esc(t('ls_chapters'))}">${chapters}</div>` : '') + obj);

    if ((d.explanation || []).length) add('ls_p2', 'p2', `<div class="prose">${d.explanation.map(s => `<h3>${esc(s.heading)}</h3>${s.html || ''}${figure(s.figure)}`).join('')}</div>`);
    if (d.caseStudy) add('ls_p3', 'p3', `<div class="prose"><h3>${esc(d.caseStudy.heading)}</h3>${d.caseStudy.html || ''}${(d.caseStudy.figures || []).map(figure).join('')}</div>`);
    if (d.simulation) {
      const s = d.simulation;
      add('ls_p4', 'p4', `<div class="prose"><h3>${esc(s.heading)}</h3>${s.scenario || ''}<p><strong>${esc(s.question)}</strong></p></div>
        <div class="opts" id="sim">${s.options.map((o, i) => `<button type="button" class="opt${simChoice === i ? (o.correct ? ' good' : ' bad') : ''}" data-i="${i}"><span class="k">${String.fromCharCode(65 + i)}</span><span>${esc(o.text)}</span></button>`).join('')}</div>
        <div id="simfb">${simChoice != null ? `<div class="fb"><strong>${esc(t(s.options[simChoice].correct ? 'ls_correct' : 'ls_wrong'))}.</strong> ${esc(s.options[simChoice].feedback)}</div>` : ''}</div>`);
    }
    if ((d.quiz || []).length) {
      const qh = d.quiz.map((q, qi) => `<div class="q"><span class="num">Q${qi + 1}</span><h4>${esc(q.q)}</h4><div class="opts">${q.options.map((o, oi) => {
        let cls = answers[qi] === oi ? ' sel' : '';
        if (submitted) cls = oi === q.answer ? ' good' : (answers[qi] === oi ? ' bad' : '');
        return `<button type="button" class="opt${cls}" data-q="${qi}" data-o="${oi}" ${submitted ? 'disabled' : ''}><span class="k">${String.fromCharCode(65 + oi)}</span><span>${esc(o)}</span></button>`;
      }).join('')}</div>${submitted ? `<div class="fb">${esc(q.explanation)}</div>` : ''}</div>`).join('');
      const score = submitted ? d.quiz.filter((q, i) => answers[i] === q.answer).length : 0;
      const pct = Math.round(score / d.quiz.length * 100);
      add('ls_p5', 'p5', qh + `<div class="msg" id="qmsg"></div>` + (submitted
        ? `<div class="score"><b>${pct}%</b><div><strong>${esc(t('ls_score'))} : ${score}/${d.quiz.length}</strong><p class="small">${esc(t(pct >= 80 ? 'ls_pass' : 'ls_fail'))}</p></div><button class="btn btn-ghost btn-sm" type="button" id="qretry">${esc(t('ls_retry'))}</button></div>`
        : `<button class="btn mt" type="button" id="qcheck">${esc(t('ls_check'))}</button>`));
    }
    if ((d.glossary || []).length) add('ls_p6', 'p6', `<div class="scroll"><table class="tbl"><thead><tr><th>${esc(t('ls_term'))}</th><th>Français</th><th>English</th></tr></thead><tbody>${d.glossary.map(g => `<tr><td>${esc(g.term)}</td><td>${esc(g.fr)}</td><td>${esc(g.en)}</td></tr>`).join('')}</tbody></table></div>`);
    if ((d.keyTakeaways || []).length) add('ls_p7', 'p7', `<ol class="takeaways">${d.keyTakeaways.map(k => `<li>${esc(k)}</li>`).join('')}</ol>` +
      `<div class="ctas mt">${d.pdf ? `<a class="btn" href="${esc(media(d.pdf))}" download>${esc(t('ls_pdf'))}</a>` : ''}<a class="btn btn-ghost" href="dashboard.html">${esc(t('ls_back'))}</a></div>`);

    $('lbody').innerHTML = parts.join('');
    $('toc').innerHTML = toc.map(([k, a], i) => `<a href="#${a}"><b>0${i + 1}</b>${esc(t(k))}</a>`).join('');
    bind();
    EFA.reveal($('lbody'));
  }
  function fmt(s) { s = Number(s) || 0; return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); }

  function bind() {
    document.querySelectorAll('.chap button').forEach(b => b.addEventListener('click', () => { const v = $('vid'); if (v) { v.currentTime = Number(b.dataset.t); v.play().catch(() => {}); } }));
    const sim = $('sim');
    if (sim) sim.querySelectorAll('.opt').forEach(b => b.addEventListener('click', () => { simChoice = Number(b.dataset.i); keep(() => render()); }));
    document.querySelectorAll('[data-q]').forEach(b => b.addEventListener('click', () => { answers[b.dataset.q] = Number(b.dataset.o); keep(() => render()); }));
    const chk = $('qcheck');
    if (chk) chk.addEventListener('click', () => {
      if (Object.keys(answers).length < data.quiz.length) { const m = $('qmsg'); m.className = 'msg info show'; m.textContent = t('ls_answer'); return; }
      submitted = true;
      const score = data.quiz.filter((q, i) => answers[i] === q.answer).length / data.quiz.length;
      if (!demo) { progress[id] = { score, passed: score >= 0.8, ts: Date.now() }; try { localStorage.setItem('efa-progress', JSON.stringify(progress)); } catch (e) {} }
      keep(() => render());
    });
    const rt = $('qretry');
    if (rt) rt.addEventListener('click', () => { answers = {}; submitted = false; keep(() => render()); });
    const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) document.querySelectorAll('.toc a').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + e.target.id));
    }), { rootMargin: '-40% 0px -55% 0px' }) : null;
    if (io) document.querySelectorAll('.part').forEach(p => io.observe(p));
  }
  function keep(fn) { const y = window.scrollY; fn(); document.querySelectorAll('.part').forEach(p => p.classList.add('in')); window.scrollTo(0, y); }

  function fail(locked) {
    $('ltitle').textContent = t(locked ? 'ls_locked' : 'ls_err');
    $('lsub').textContent = locked ? t('ls_locked_p') : '';
    $('lbody').innerHTML = `<div class="ctas">${locked ? `<a class="btn" href="index.html#access">${esc(t('db_unlock'))}</a>` : ''}<a class="btn btn-ghost" href="lesson.html?demo=1">${esc(t('pv_demo'))}</a></div>`;
    $('toc').innerHTML = '';
  }
  async function go(L) {
    try { data = await load(L); render(); }
    catch (e) { if (e.message !== 'auth') fail(!!e.locked); }
  }
  EFA.onLang((L) => { go(L); });
})();
