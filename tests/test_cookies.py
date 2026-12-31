#!/usr/bin/env python3
"""Cookies e consentimento. Uso: python3 tests/test_cookies.py [URL]   (sem URL, sobe um servidor local)
Usa um ID falso do GA4 e intercepta o Google: nada é enviado de verdade."""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []
def ok(c, n):
    print(('  ✓ ' if c else '  ✗ ') + n)
    if not c: falhas.append(n)
if len(sys.argv) > 1: U = sys.argv[1]
else:
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=RAIZ))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f'http://127.0.0.1:{srv.server_port}/'
CFG = "window.AUDIENCIA_CONFIG={ga4:'%s',versao:'teste',validadeDias:365};"
ROLA = "scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*.27,behavior:'instant'})"
def novo(b, ga, erros, **kw):
    c = b.new_context(**kw); req = []
    c.route('**/audiencia-config.js', lambda r: r.fulfill(content_type='application/javascript', body=CFG % ga))
    def g(r): req.append(r.request.url); r.fulfill(content_type='application/javascript', body='')
    c.route('**/*googletagmanager.com/**', g); c.route('**/*google-analytics.com/**', g)
    pg = c.new_page(); pg.on('pageerror', lambda e: erros.append(str(e))); pg.goto(U); pg.evaluate(ROLA); pg.wait_for_selector('.ck-convite[open]'); pg.wait_for_timeout(800)
    return c, pg, req
def fila(pg): return pg.evaluate('JSON.stringify(dataLayer.map(a=>Array.from(a)))')
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    c, pg, req = novo(b, '', erros, viewport={'width': 1440, 'height': 900})
    ok(pg.locator('.ck-escolhas button').all_inner_texts() == ['Aceitar todos e continuar', 'Continuar apenas com os necessários', 'Personalizar'], 'janela central com três opções')
    ok(pg.evaluate("document.querySelector('.ck-convite').matches(':modal') && document.activeElement.id === 'ck-convite-h'"), 'janela modal, foco no título e não no aceite')
    ok(pg.evaluate("(()=>{const f=[...document.querySelectorAll('.ck-escolhas button')].map(b=>{const s=getComputedStyle(b);return [s.backgroundColor,s.color,s.fontSize,s.fontWeight,s.borderColor,b.offsetHeight].join()});return new Set(f).size===1})()"), 'aceitar, recusar e personalizar com o mesmo destaque')
    ok(pg.evaluate("(()=>{const r=document.querySelector('.ck-cartaz').getBoundingClientRect();return Math.abs(r.left+r.right-innerWidth)<3&&Math.abs(r.top+r.bottom-innerHeight)<3})()"), 'centralizada na tela')
    ok('blur' in pg.evaluate("getComputedStyle(document.querySelector('.ck-convite'),'::backdrop').backdropFilter"), 'fundo desfocado')
    pg.keyboard.press('Tab'); ok(pg.evaluate("!!document.activeElement.closest('.ck-convite')"), 'teclado fica dentro da janela')
    pg.click('[data-ck=aceitar]'); pg.wait_for_timeout(500)
    ok(not req, 'sem ID do GA4 nada é baixado, mesmo aceitando')
    pg.reload(); pg.evaluate(ROLA); pg.wait_for_timeout(9000); ok(pg.locator('.ck-convite').count() == 0, 'janela não volta depois da escolha'); c.close()
    c, pg, req = novo(b, 'G-TESTE12345', erros, viewport={'width': 1440, 'height': 900})
    pg.wait_for_timeout(500)
    ok(not req and '_ga' not in pg.evaluate('document.cookie'), 'nada é rastreado antes da escolha')
    pg.click('[data-ck=necessarios]'); pg.wait_for_timeout(400)
    ok(not req and pg.evaluate("poesiaMede('x')") is False, 'recusar bloqueia o GA4')
    pg.locator('footer [data-preferencias-cookies]').click(); pg.wait_for_timeout(300)
    ok(pg.locator('.ck-dialogo[open]').count() == 1 and not pg.is_checked('#ck-medicao'), 'rodapé abre as preferências com a escolha atual')
    pg.check('#ck-medicao'); pg.click('[data-ck=salvar]'); pg.wait_for_timeout(500)
    ok(any('G-TESTE12345' in u for u in req), 'permitir carrega o GA4')
    f = fila(pg); ok('"analytics_storage":"granted"' in f and '"ad_storage":"granted"' not in f and '"allow_google_signals":false' in f, 'só medição, publicidade sempre negada')
    pg.locator('a.folheto[data-cordel]').first.click(); pg.wait_for_timeout(400)
    c.grant_permissions(['clipboard-read', 'clipboard-write']); pg.click('.leitor-partilha'); pg.wait_for_timeout(400)
    f = fila(pg); ok('"ler_cordel"' in f and '"share"' in f, 'leitura e compartilhamento medidos')
    ok('#txt-' in pg.evaluate('navigator.clipboard.readText()'), 'link copiado aponta para o cordel')
    pg.keyboard.press('Escape'); pg.evaluate("document.cookie='_ga=1; path=/'"); pg.evaluate('poesiaCookies.abrir()')
    pg.click('.ck-dialogo [data-ck=necessarios]'); pg.wait_for_timeout(300)
    ok('_ga' not in pg.evaluate('document.cookie') and pg.evaluate("window['ga-disable-G-TESTE12345']"), 'revogar desliga e apaga _ga'); c.close()
    V = {'width': 390, 'height': 844}; ESC = "JSON.parse(localStorage.getItem('poesia-consentimento')||'null')"
    for nome, fecha in (('X', lambda pg: pg.click('.ck-convite .ck-fechar')), ('Esc', lambda pg: pg.keyboard.press('Escape')), ('toque fora', lambda pg: pg.mouse.click(20, 20))):
        c, pg, req = novo(b, 'G-TESTE12345', erros, viewport=V); fecha(pg); pg.wait_for_timeout(300)
        e = pg.evaluate(ESC); solto = pg.evaluate("!document.documentElement.classList.contains('travado')")
        pg.reload(); pg.evaluate(ROLA); pg.wait_for_timeout(1200)
        ok(e and e['medicao'] is False and solto and not req and pg.locator('.ck-convite').count() == 0, f'fechar por {nome} segue só com os necessários e não volta a incomodar'); c.close()
    c, pg, req = novo(b, 'G-TESTE12345', erros, viewport=V)
    pg.click('[data-ck=personalizar]'); pg.wait_for_timeout(300)
    ok(pg.locator('.ck-dialogo[open]').count() == 1 and not pg.is_checked('#ck-medicao'), 'personalizar abre com a medição desmarcada')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    ok(pg.locator('.ck-convite[open]').count() == 1 and pg.evaluate(ESC) is None, 'sair das preferências sem escolher volta à pergunta, sem gravar')
    pg.click('[data-ck=personalizar]'); pg.click('.ck-dialogo [data-ck=salvar]'); pg.wait_for_timeout(300)
    ok(pg.evaluate(ESC)['medicao'] is False and not req and pg.locator('.ck-convite').count() == 0, 'salvar sem marcar nada recusa'); c.close()
    c = b.new_context(viewport=V); req = []
    c.route('**/*googletagmanager.com/**', lambda r: (req.append(r.request.url), r.fulfill(content_type='application/javascript', body='')))
    pg = c.new_page(); pg.goto(U + 'privacidade/'); pg.evaluate(ROLA); pg.wait_for_timeout(9000)
    ok(pg.locator('.ck-convite').count() == 0 and not req, 'política pode ser lida sem janela por cima e sem rastreio')
    for dias, volta in ((200, 0), (400, 1)):
        pg.evaluate("d=>localStorage.setItem('poesia-consentimento',JSON.stringify({versao:'2026-12-30',medicao:true,data:new Date(Date.now()-d*864e5).toISOString()}))", dias)
        req.clear(); pg.goto(U); pg.evaluate(ROLA); pg.wait_for_timeout(1300)
        ok(pg.locator('.ck-convite').count() == volta and bool(req) != bool(volta), f'escolha de {dias} dias atrás ' + ('expirou: pergunta de novo e bloqueia' if volta else 'continua valendo'))
    c.close()
    def cru(**kw):
        c = b.new_context(viewport=V, is_mobile=True, has_touch=True, **kw); r = []
        c.route('**/*googletagmanager.com/**', lambda x: (r.append(x.request.url), x.fulfill(content_type='application/javascript', body='')))
        pg = c.new_page(); pg.on('pageerror', lambda e: erros.append(str(e))); pg.goto(U); return c, pg, r
    TEM = "document.querySelectorAll('.ck-convite[open]').length"; Y = 'pageYOffset'
    c, pg, req = cru(); pg.wait_for_timeout(6500); antes = pg.evaluate(TEM); pg.wait_for_timeout(2500)
    ok(antes == 0 and pg.evaluate(TEM) == 1 and not req, 'parado: conteúdo livre no começo, pergunta perto dos 8 s, nada rastreado'); c.close()
    c, pg, req = cru(); pg.evaluate(ROLA.replace('.27', '.2')); pg.wait_for_timeout(900); antes = pg.evaluate(TEM)
    pg.evaluate(ROLA); pg.wait_for_timeout(100); pg.evaluate("document.querySelector('[data-ck=aceitar]').click()"); pg.wait_for_timeout(100)
    ok(antes == 0 and pg.evaluate(TEM) == 1 and pg.evaluate(ESC) is None, 'aos 20% nada, aos 25% pergunta; toque acidental na abertura não vale como aceite')
    pg.wait_for_timeout(800); y = pg.evaluate(Y); pg.tap('[data-ck=necessarios]'); pg.wait_for_timeout(500)
    ok(y > 500 and abs(pg.evaluate(Y) - y) <= 1 and pg.evaluate(TEM) == 0, f'posição de rolagem preservada ao recusar ({y:.0f}px)'); c.close()
    c, pg, req = cru(); pg.evaluate(ROLA); pg.wait_for_timeout(1000); y = pg.evaluate(Y); pg.tap('[data-ck=aceitar]'); pg.wait_for_timeout(500)
    ok(abs(pg.evaluate(Y) - y) <= 1 and len(req) == 1, 'aceitar preserva a posição e só então carrega o GA4'); c.close()
    c, pg, req = cru(); pg.evaluate(ROLA); pg.wait_for_timeout(1000); y = pg.evaluate(Y); pg.tap('[data-ck=personalizar]'); pg.wait_for_timeout(300)
    pg.tap('.ck-dialogo [data-ck=salvar]'); pg.wait_for_timeout(500)
    ok(abs(pg.evaluate(Y) - y) <= 1 and pg.evaluate("!document.documentElement.classList.contains('travado')"), 'personalizar preserva a posição e libera a rolagem'); c.close()
    c, pg, req = cru(); pg.evaluate("document.querySelector('a.folheto[data-cordel]').click()"); pg.wait_for_timeout(9500)
    lendo = pg.evaluate(TEM); pg.keyboard.press('Escape'); pg.wait_for_timeout(1500)
    ok(lendo == 0 and pg.evaluate(TEM) == 1, 'não interrompe a leitura de um cordel: pergunta ao fechar'); c.close()
    c, pg, req = cru(); pg.wait_for_timeout(5000); pg.goto(U + '404.html'); pg.wait_for_timeout(1200); antes = pg.evaluate(TEM); pg.wait_for_timeout(3000)
    ok(antes == 0 and pg.evaluate(TEM) == 1, 'a contagem dos 8 s continua ao trocar de página'); c.close()
    c, pg, req = cru(); pg.evaluate("poesiaCookies.abrir()"); pg.wait_for_timeout(200); pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    ok(pg.evaluate(TEM) == 0, 'fechar as preferências do rodapé não antecipa a pergunta'); c.close()
    for w, h in ((320, 568), (360, 640), (360, 740), (390, 844), (768, 1024), (430, 932), (844, 390), (1440, 900)):
        c, pg, req = novo(b, '', erros, viewport={'width': w, 'height': h}, is_mobile=w < 900, has_touch=w < 900)
        a = pg.evaluate("""()=>{const k=document.querySelector('.ck-cartaz').getBoundingClientRect(),B=[...document.querySelectorAll('.ck-escolhas button')].map(b=>b.getBoundingClientRect());
            const x=(k.left+k.right)/2;
            return [document.documentElement.scrollWidth,k.top>=0&&k.bottom<=innerHeight+1,Math.min(...B.map(r=>r.height)),B.every(r=>r.bottom<=innerHeight),Math.abs(k.top+k.bottom-innerHeight)<4&&Math.abs(x-innerWidth/2)<9]}""")
        ok(a[0] <= w and a[1] and a[2] >= 44 and a[3] and a[4], f'{w}x{h}: central, cabe na tela, três botões à vista com {a[2]:.0f}px, sem rolagem lateral {a}')
        pg.click('[data-ck=personalizar]'); pg.wait_for_timeout(400)
        ok(w > 520 or pg.evaluate("[...document.querySelectorAll('.ck-dialogo .ck-acoes button')].every(b=>{const r=b.getBoundingClientRect();return r.bottom<=innerHeight&&r.height>=44})"), f'{w}x{h}: nas preferências, aceitar e recusar à vista'); c.close()
    c, pg, req = novo(b, '', erros, viewport=V, reduced_motion='reduce')
    ok(pg.evaluate("getComputedStyle(document.querySelector('.ck-convite')).animationName") == 'none', 'movimento reduzido respeitado'); c.close()
    # contagem sem cookies: só totais, sem gravar nada, para quando a pessoa recusa
    def conta(**kw):
        c = b.new_context(viewport=V, is_mobile=True, has_touch=True, **kw); r = []
        c.route('**/contagem-poesia.bourbonfilms.workers.dev/**', lambda x: (r.append(json.loads(x.request.post_data)), x.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*'})))
        c.route('**/*googletagmanager.com/**', lambda x: x.fulfill(content_type='application/javascript', body=''))
        pg = c.new_page(); pg.on('pageerror', lambda e: erros.append(str(e))); return c, pg, r
    c, pg, r = conta(); pg.goto(U + '?utm_source=instagram&utm_campaign=bio'); pg.wait_for_timeout(600)
    ok(len(r) == 1 and set(r[0]) == {'r', 'c', 'a', 'e', 'p'} and r[0]['c'] == 'instagram / bio' and r[0]['a'] == 'm' and r[0]['e'] is True, f'contagem: uma chegada, só dados agregáveis {r}')
    ok(pg.evaluate("document.cookie") == '' and pg.evaluate("Object.keys(localStorage).length") == 0, 'contagem não grava nada no aparelho')
    pg.evaluate("document.querySelector('a.folheto[data-cordel]').click()"); pg.wait_for_timeout(500); pg.keyboard.press('Escape'); pg.evaluate("document.querySelector('a.folheto[data-cordel]').click()"); pg.wait_for_timeout(300); pg.keyboard.press('Escape')
    ok(len(r) == 2 and r[1]['g'] == 'cordel' and r[1]['k'] and r[1]['o'], f'contagem: cordel lido soma uma vez {r[1:]}')
    pg.evaluate(ROLA); pg.wait_for_selector('.ck-convite[open]'); pg.wait_for_timeout(800); pg.tap('.ck-convite [data-ck=necessarios]'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate("document.querySelectorAll('a.folheto[data-cordel]')[1].click()"); pg.wait_for_timeout(300)
    ok(len(r) == 2, 'quem escolhe só os necessários deixa de ser contado'); c.close()
    c, pg, r = conta(); c.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{value:true})"); pg.goto(U); pg.wait_for_timeout(600)
    ok(not r, 'sinal de privacidade do navegador desliga a contagem'); c.close()
    ok(not erros, f'sem erros de JS {erros[:2]}'); b.close()
print('\n' + ('TODOS OS TESTES PASSARAM' if not falhas else f'FALHAS: {len(falhas)}')); sys.exit(bool(falhas))
