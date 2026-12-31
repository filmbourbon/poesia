/* De nada em nada, tudo.  Cookies, consentimento e medição de audiência.
   Regras (LGPD e guia de cookies da ANPD):
   - nada opcional roda antes de uma escolha: o Google Analytics só é baixado depois de "Aceitar todos"
     ou de ligar "Medição de audiência" em Personalizar;
   - aceitar e recusar custam um toque, com o mesmo destaque;
   - a escolha fica guardada só neste navegador e pode ser mudada pelo rodapé a qualquer momento;
   - nenhum dado pessoal é enviado: sem e-mail, sem nome, sem identificador de usuário,
     sem sinais de publicidade do Google. */
(function () {
  'use strict';

  var doc = document;
  var CFG = window.AUDIENCIA_CONFIG || {};
  var CHAVE = 'poesia-consentimento';
  var ID = /^G-[A-Z0-9]{4,16}$/.test(CFG.ga4 || '') ? CFG.ga4 : '';
  var POLITICA = '/privacidade/#cookies';
  var carregado = false;

  function seguro(nome, fn) { try { return fn(); } catch (e) { if (window.console) console.warn('[' + nome + ']', e); } }

  /* ---------- escolha guardada ---------- */
  function le() {
    return seguro('le', function () {
      var s = JSON.parse(localStorage.getItem(CHAVE) || 'null');
      if (!s || s.versao !== CFG.versao) return null;
      var dias = (Date.now() - new Date(s.data).getTime()) / 864e5;
      if (!(dias >= 0) || dias > (CFG.validadeDias || 365)) return null;
      return s;
    }) || null;
  }
  function grava(medicao) {
    var s = { versao: CFG.versao, medicao: !!medicao, data: new Date().toISOString() };
    seguro('grava', function () { localStorage.setItem(CHAVE, JSON.stringify(s)); });
    return s;
  }

  /* ---------- Google Analytics 4: só depois do consentimento ---------- */
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  gtag('consent', 'default', {
    analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied',
    ad_personalization: 'denied', functionality_storage: 'denied', personalization_storage: 'denied',
    security_storage: 'granted', wait_for_update: 500
  });

  function liga() {
    if (!ID) return;
    window['ga-disable-' + ID] = false;
    gtag('consent', 'update', { analytics_storage: 'granted' });
    if (carregado) return;
    carregado = true;
    var s = doc.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(ID);
    doc.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', ID, {
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      cookie_flags: 'SameSite=Lax;Secure',
      page_title: doc.title,
      canal: canal()
    });
  }

  function desliga() {
    if (ID) window['ga-disable-' + ID] = true;
    gtag('consent', 'update', { analytics_storage: 'denied' });
    /* apaga os cookies que o GA4 tenha criado */
    seguro('apaga', function () {
      var host = location.hostname, partes = host.split('.'), dominios = ['', host];
      for (var i = 0; i < partes.length - 1; i++) dominios.push('.' + partes.slice(i).join('.'));
      doc.cookie.split(';').forEach(function (c) {
        var nome = c.split('=')[0].trim();
        if (!/^_ga(_|$)|^_gid$|^_gat/.test(nome)) return;
        dominios.forEach(function (d) {
          doc.cookie = nome + '=; Max-Age=0; path=/' + (d ? '; domain=' + d : '') + '; SameSite=Lax; Secure';
        });
      });
    });
  }

  /* origem da visita, só como categoria (nada de endereço completo) */
  function canal() {
    var u = seguro('canal', function () { return new URL(location.href); });
    var fonte = u && u.searchParams.get('utm_source');
    if (fonte) return fonte.toLowerCase().slice(0, 40);
    var r = doc.referrer || '';
    if (!r || r.indexOf(location.host) > -1) return 'direto';
    if (/instagram\.com|l\.instagram/.test(r)) return 'instagram';
    if (/google\./.test(r)) return 'google';
    if (/facebook\.com|fb\.me/.test(r)) return 'facebook';
    if (/whatsapp|wa\.me/.test(r)) return 'whatsapp';
    if (/youtube\.com|youtu\.be/.test(r)) return 'youtube';
    if (/t\.co|twitter|x\.com/.test(r)) return 'x';
    if (/tiktok/.test(r)) return 'tiktok';
    if (/bing\.|duckduckgo|yahoo|ecosia/.test(r)) return 'outros buscadores';
    return 'outros sites';
  }

  /* API usada pelo site. Sem consentimento, o evento é descartado (não fica guardado para depois). */
  window.poesiaMede = function (evento, params) {
    var s = le();
    if (!ID || !s || !s.medicao || !carregado) return false;
    gtag('event', evento, params || {});
    return true;
  };

  /* ---------- interface ---------- */
  var aviso, dlg;

  function botao(txt, acao, classe) {
    var b = doc.createElement('button');
    b.type = 'button';
    b.className = 'ck-btn' + (classe ? ' ' + classe : '');
    b.dataset.ck = acao;
    b.textContent = txt;
    return b;
  }

  function montaAviso() {
    aviso = doc.createElement('aside');
    aviso.className = 'ck-aviso';
    aviso.setAttribute('role', 'region');
    aviso.setAttribute('aria-label', 'Aviso de cookies');
    aviso.innerHTML =
      '<p class="ck-texto">Utilizamos cookies para melhorar sua experiência e compreender como a poesia chega até você. ' +
      '<a href="' + POLITICA + '">Saiba mais</a></p>' +
      '<div class="ck-acoes"></div>';
    var acoes = aviso.querySelector('.ck-acoes');
    acoes.appendChild(botao('Aceitar todos', 'aceitar'));
    acoes.appendChild(botao('Apenas necessários', 'necessarios'));
    acoes.appendChild(botao('Personalizar', 'personalizar', 'ck-btn-leve'));
    doc.body.appendChild(aviso);
    aviso.addEventListener('click', clique);
    requestAnimationFrame(function () {
      if (!aviso) return;
      if (!cobreBotao()) { aviso.classList.add('on'); return; }
      /* tapa um botão da capa: espera a pessoa começar a rolar (nada é medido até lá) */
      aviso.style.visibility = 'hidden';
      var inicio = window.pageYOffset;
      window.addEventListener('scroll', function espera() {
        if (Math.abs(window.pageYOffset - inicio) < 120) return;
        window.removeEventListener('scroll', espera);
        if (aviso) { aviso.style.visibility = ''; aviso.classList.add('on'); }
      }, { passive: true });
    });
  }

  function cobreBotao() {
    var a = aviso.getBoundingClientRect();
    return Array.prototype.some.call(doc.querySelectorAll('main .btn'), function (e) {
      var r = e.getBoundingClientRect();
      return r.width && r.right > a.left && r.left < a.right && r.bottom > a.top - 14 && r.top < a.bottom;
    });
  }

  function fechaAviso() {
    if (!aviso) return;
    var a = aviso; aviso = null;
    a.classList.remove('on');
    a.classList.add('saindo');
    setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 300);
  }

  function montaDialogo() {
    dlg = doc.createElement('dialog');
    dlg.className = 'ck-dialogo';
    dlg.setAttribute('aria-labelledby', 'ck-h');
    dlg.innerHTML =
      '<form method="dialog" class="ck-folha">' +
      '<h2 id="ck-h">Preferências de cookies</h2>' +
      '<p class="ck-intro">Você escolhe o que este site pode usar. A escolha fica guardada só neste navegador e pode ser mudada pelo link "Cookies" no rodapé.</p>' +
      '<fieldset class="ck-cat">' +
      '<legend>Necessários</legend>' +
      '<label class="ck-chave"><input type="checkbox" checked disabled><span>Sempre ligados</span></label>' +
      '<p>Guardam a sua escolha sobre cookies. Não identificam você e não saem do seu navegador.</p>' +
      '</fieldset>' +
      '<fieldset class="ck-cat">' +
      '<legend>Medição de audiência</legend>' +
      '<label class="ck-chave"><input type="checkbox" id="ck-medicao"><span>Permitir</span></label>' +
      '<p>Google Analytics 4, em números agregados: quantas pessoas visitam, de que região aproximada, por qual canal chegam, quais capítulos e cordéis são lidos e por quanto tempo. Sem publicidade, sem sinais do Google para anúncios e sem identificar ninguém.</p>' +
      (ID ? '' : '<p class="ck-nota">A medição ainda não foi ativada neste site: mesmo permitindo, nada é coletado por enquanto.</p>') +
      '</fieldset>' +
      '<p class="ck-intro">Você também pode bloquear cookies nas configurações do seu navegador. <a href="' + POLITICA + '">Política de cookies</a></p>' +
      '<div class="ck-acoes">' +
      '<button type="button" class="ck-btn" data-ck="salvar">Salvar escolha</button>' +
      '<button type="button" class="ck-btn" data-ck="aceitar">Aceitar todos</button>' +
      '<button type="button" class="ck-btn" data-ck="necessarios">Apenas necessários</button>' +
      '</div>' +
      '<button type="button" class="ck-fechar" data-ck="fechar" aria-label="Fechar preferências"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 4l12 12M16 4L4 16" stroke="currentColor" stroke-width="2.4"/></svg></button>' +
      '</form>';
    doc.body.appendChild(dlg);
    dlg.addEventListener('click', function (ev) {
      if (ev.target === dlg) { dlg.close(); return; }
      clique(ev);
    });
    dlg.addEventListener('close', function () { doc.documentElement.classList.remove('travado'); });
  }

  var origemFoco = null;
  function abrePreferencias(opener) {
    if (!dlg) montaDialogo();
    var s = le();
    dlg.querySelector('#ck-medicao').checked = !!(s && s.medicao);
    origemFoco = opener || doc.activeElement;
    if (typeof dlg.showModal === 'function') { dlg.showModal(); doc.documentElement.classList.add('travado'); }
    else dlg.setAttribute('open', '');
    dlg.querySelector('#ck-medicao').focus();
  }
  function fechaPreferencias() {
    if (dlg && dlg.open) dlg.close();
    if (origemFoco && doc.contains(origemFoco) && origemFoco.focus) origemFoco.focus();
  }

  function decide(medicao) {
    grava(medicao);
    if (medicao) liga(); else desliga();
    fechaAviso();
    fechaPreferencias();
    avisa(medicao ? 'Preferência salva: medição de audiência permitida.' : 'Preferência salva: apenas cookies necessários.');
  }

  function clique(ev) {
    var b = ev.target.closest('[data-ck]');
    if (!b) return;
    var a = b.dataset.ck;
    if (a === 'aceitar') decide(true);
    else if (a === 'necessarios') decide(false);
    else if (a === 'personalizar') abrePreferencias(b);
    else if (a === 'salvar') decide(dlg.querySelector('#ck-medicao').checked);
    else if (a === 'fechar') fechaPreferencias();
  }

  var vivo;
  function avisa(txt) {
    if (!vivo) {
      vivo = doc.createElement('p');
      vivo.className = 'visualmente-oculto ck-vivo';
      vivo.setAttribute('role', 'status');
      doc.body.appendChild(vivo);
    }
    vivo.textContent = '';
    setTimeout(function () { vivo.textContent = txt; }, 30);
  }

  /* ---------- medições do site (só chegam ao GA4 com consentimento) ---------- */
  function medicoes() {
    var vistos = {};
    /* capítulos lidos */
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          if (!e.isIntersecting || vistos[e.target.id]) return;
          vistos[e.target.id] = 1;
          io.unobserve(e.target);
          var t = e.target.querySelector('.etiqueta-t, h2');
          window.poesiaMede('ver_capitulo', { capitulo: e.target.id, titulo: t ? t.textContent.trim().slice(0, 80) : '' });
        });
      }, { threshold: 0.35 });
      Array.prototype.forEach.call(doc.querySelectorAll('section.cap[id], #fim'), function (s) { io.observe(s); });
    }
    /* leitura de cordel, compartilhamento: eventos publicados pelo site.js */
    doc.addEventListener('poesia:leitura', function (ev) {
      var d = ev.detail || {};
      window.poesiaMede('ler_cordel', { cordel: d.id, titulo: d.titulo, poeta: d.autor });
    });
    doc.addEventListener('poesia:compartilhou', function (ev) {
      var d = ev.detail || {};
      window.poesiaMede('share', { method: d.metodo, content_type: 'cordel', item_id: d.id, poeta: d.autor });
    });
    doc.addEventListener('click', function (ev) {
      var el = ev.target.closest('a, button');
      if (!el) return;
      if (el.matches('.filtro[data-filtro]')) window.poesiaMede('filtrar_vozes', { tradicao: el.dataset.filtro });
      else if (el.closest('.video[data-yt]')) window.poesiaMede('ver_video', { video: el.closest('.video').dataset.titulo || '' });
      else if (/^mailto:/.test(el.getAttribute('href') || '')) window.poesiaMede('interesse_cultural', { acao: 'email_producao', secao: secao(el) });
      else if (/^tel:/.test(el.getAttribute('href') || '')) window.poesiaMede('interesse_cultural', { acao: 'ligar_producao', secao: secao(el) });
      else if (el.matches('a[href="#apoie"], a[href="#carta"]')) window.poesiaMede('interesse_cultural', { acao: 'ir_' + el.getAttribute('href').slice(1), secao: secao(el) });
      else if (el.matches('a[href^="http"]') && el.hostname !== location.hostname) window.poesiaMede('saida', { destino: el.hostname });
    });
    var email = doc.getElementById('carta-email');
    if (email) email.addEventListener('focus', function () { window.poesiaMede('interesse_cultural', { acao: 'carta_da_poesia' }); }, { once: true });
  }
  function secao(el) { var s = el.closest('section[id]'); return s ? s.id : ''; }

  /* ---------- início ---------- */
  function inicia() {
    Array.prototype.forEach.call(doc.querySelectorAll('[data-preferencias-cookies]'), function (b) {
      b.addEventListener('click', function (ev) { ev.preventDefault(); abrePreferencias(b); });
    });
    var s = le();
    if (s) { if (s.medicao) liga(); }
    else setTimeout(montaAviso, 900);
    medicoes();
  }
  window.poesiaCookies = { abrir: abrePreferencias, escolha: le, ativo: function () { return !!ID; } };

  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', function () { seguro('cookies', inicia); });
  else seguro('cookies', inicia);
})();
