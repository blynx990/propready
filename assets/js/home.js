/* Home: rotate lesson-preview captions and chapters. */
(function () {
  const cap = document.getElementById('cap');
  const chs = document.querySelectorAll('.chapters li');
  if (!cap || !chs.length) return;
  const keys = ['pv_c1', 'pv_c2', 'pv_c3'];
  let i = 0;
  setInterval(() => {
    i = (i + 1) % keys.length;
    cap.dataset.i = keys[i];
    cap.textContent = EFA.t(keys[i]);
    chs.forEach((li, j) => li.classList.toggle('on', j === (i % chs.length)));
  }, 6000);
})();
