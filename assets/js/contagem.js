/* Contagem de audiência sem cookies: soma a chegada em totais do dia. Nada é gravado no aparelho, nem código de visitante.
   Quem escolheu "Apenas necessários" não é contado a partir daí. Endereço vazio = desligada. */
(function () {
  'use strict';
  var URL_C = 'https://contagem-poesia.bourbonfilms.workers.dev/c';
  if (!URL_C || navigator.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  function recusou() {
    try {
      var p = JSON.parse(localStorage.getItem('poesia-consentimento') || 'null');
      return !!(p && !p.medicao);
    } catch (e) { return false; }
  }
  function envia(d) {
    if (recusou()) return;
    d.p = location.pathname;
    fetch(URL_C, { method: 'POST', mode: 'cors', credentials: 'omit', keepalive: true, referrerPolicy: 'no-referrer', body: JSON.stringify(d) }).catch(function () {});
  }
  var q = new URLSearchParams(location.search), nav = (performance.getEntriesByType('navigation')[0] || {}).type || 'navigate', w = Math.min(screen.width, screen.height);
  var campanha = ['utm_source', 'utm_medium', 'utm_campaign'].map(function (k) { return (q.get(k) || '').slice(0, 30); }).filter(Boolean).join(' / ');
  envia({ r: document.referrer.split('?')[0].slice(0, 200), c: campanha, a: w < 600 ? 'm' : w < 1000 && navigator.maxTouchPoints ? 't' : 'd', e: nav === 'navigate' });
  var lidos = {};
  document.addEventListener('poesia:leitura', function (ev) {
    var d = ev.detail || {}; if (!d.id || lidos[d.id]) return;
    lidos[d.id] = d.titulo || d.id; envia({ g: 'cordel', k: d.titulo || d.id, o: d.autor || '' });
  });
  document.addEventListener('poesia:compartilhou', function (ev) { var d = ev.detail || {}; if (d.id) envia({ g: 'partilha', k: lidos[d.id] || d.id }); });
})();
