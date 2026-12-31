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
COBRE = '''()=>{const e=document.querySelector('.ck-aviso.on');if(!e)return [];const a=e.getBoundingClientRect();
return [...document.querySelectorAll('main .btn')].filter(b=>{const r=b.getBoundingClientRect();return r.width&&r.right>a.left&&r.left<a.right&&r.bottom>a.top&&r.top<a.bottom}).map(b=>b.textContent.trim())}'''
def novo(b, ga, erros, **kw):
    c = b.new_context(**kw); req = []
    c.route('**/audiencia-config.js', lambda r: r.fulfill(content_type='application/javascript', body=CFG % ga))
    def g(r): req.append(r.request.url); r.fulfill(content_type='application/javascript', body='')
    c.route('**/*googletagmanager.com/**', g); c.route('**/*google-analytics.com/**', g)
    pg = c.new_page(); pg.on('pageerror', lambda e: erros.append(str(e))); pg.goto(U); pg.wait_for_timeout(1400)
    capa = pg.evaluate(COBRE); ok(not capa, f"{kw['viewport']['width']}x{kw['viewport']['height']}: aviso não tapa botões da capa {capa}")
    pg.evaluate('scrollBy({top: 300, behavior: "instant"})'); pg.wait_for_selector('.ck-aviso.on')
    return c, pg, req
def fila(pg): return pg.evaluate('JSON.stringify(dataLayer.map(a=>Array.from(a)))')
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    c, pg, req = novo(b, '', erros, viewport={'width': 1440, 'height': 900})
    ok(pg.locator('.ck-aviso button').count() == 3, 'aviso com três opções')
    pg.click('[data-ck=aceitar]'); pg.wait_for_timeout(500)
    ok(not req, 'sem ID do GA4 nada é baixado, mesmo aceitando')
    pg.reload(); pg.wait_for_timeout(1500); ok(pg.locator('.ck-aviso').count() == 0, 'aviso não volta depois da escolha'); c.close()
    c, pg, req = novo(b, 'G-TESTE12345', erros, viewport={'width': 1440, 'height': 900})
    pg.mouse.wheel(0, 2500); pg.wait_for_timeout(500)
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
    for w, h in ((320, 568), (360, 740), (390, 844), (768, 1024), (430, 932), (844, 390)):
        c, pg, req = novo(b, '', erros, viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
        a = pg.evaluate("(()=>{const e=document.querySelector('.ck-aviso').getBoundingClientRect();return [document.documentElement.scrollWidth,e.height,Math.min(...[...document.querySelectorAll('.ck-aviso button')].map(b=>b.offsetHeight))]})()")
        ok(a[0] <= w and a[1] <= h * .4 and a[2] >= 44, f'{w}x{h}: aviso com {a[1]:.0f}px, toque de {a[2]}px, sem rolagem lateral'); c.close()
    ok(not erros, f'sem erros de JS {erros[:2]}'); b.close()
print('\n' + ('TODOS OS TESTES PASSARAM' if not falhas else f'FALHAS: {len(falhas)}')); sys.exit(bool(falhas))
