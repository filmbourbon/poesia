#!/usr/bin/env python3
"""Testes estruturais (sem navegador). Uso: python3 tests/test_estrutura.py
Verifica arquivos, links internos, acessibilidade básica, segurança e conteúdo obrigatório."""
import os, re, sys
from html.parser import HTMLParser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read()
falhas = []

def ok(cond, nome):
    print(('  ✓ ' if cond else '  ✗ ') + nome)
    if not cond:
        falhas.append(nome)

class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags = []
    def handle_starttag(self, t, a):
        self.tags.append((t, dict(a)))
p = P(); p.feed(html)
tags = p.tags
ids = [a['id'] for t, a in tags if 'id' in a]

print('\nARQUIVOS')
for f in ['index.html', 'CNAME', 'og-poesia-2026.jpg', 'assets/css/site.css', 'assets/js/site.js', 'assets/js/boot.js']:
    ok(os.path.isfile(os.path.join(RAIZ, f)), f)
ok(open(os.path.join(RAIZ, 'CNAME')).read().strip() == 'www.poesia.art.br', 'CNAME = www.poesia.art.br')
refs = re.findall(r'(?:src|href)="((?:assets/)[^"#?]+)"', html)
css = open(os.path.join(RAIZ, 'assets/css/site.css'), encoding='utf-8').read()
refs += ['assets/css/' + r for r in re.findall(r'url\("(\.\./[^"]+)"\)', css)]
faltando = [r for r in refs if not os.path.isfile(os.path.normpath(os.path.join(RAIZ, r)))]
ok(not faltando, f'todos os {len(refs)} arquivos referenciados existem {faltando}')
ok(len(html.encode()) < 200_000, f'index.html leve ({len(html.encode()) // 1024} KB)')
ok('data:image/png;base64' not in html, 'sem imagens base64 pesadas no HTML')

print('\nLINKS INTERNOS')
ok(len(ids) == len(set(ids)), 'ids únicos')
ancoras = set(re.findall(r'href="#([^"]+)"', html))
quebradas = [a for a in ancoras if a not in ids]
ok(not quebradas, f'{len(ancoras)} âncoras internas resolvem {quebradas}')

print('\nSEO E INSTITUCIONAL')
ok('<link rel="canonical" href="https://www.poesia.art.br/">' in html, 'canonical www')
ok('og:image' in html and 'og-poesia-2026.jpg' in html, 'Open Graph com imagem nova')
ok(html.count('PRONAC 258413') >= 3, 'PRONAC 258413 presente')
ok('Lei de Incentivo' in html and 'Ministério da Cultura' in html, 'selos MinC e Lei de Incentivo')
ok('bourbonfilms@gmail.com' in html and '+5583998683878' in html, 'contatos da produção')
ok(len([t for t, a in tags if t == 'h1']) == 1, 'exatamente um h1')

print('\nCONTEÚDO PRESERVADO')
ok(html.count('class="folheto"') == 20, '20 folhetos no acervo')
ok(html.count('class="texto-cordel"') == 20, '20 textos de cordel (fallback sem JS)')
ok(html.count('data-verificado="nao"') == 19 and html.count('aviso-provisorio') == 19, '19 trechos marcados como provisórios')
for verso in ['Senhores críticos, basta', 'Fazer o côco rodar.', 'Pelo prazer de cantar.', 'E um verso em cada fulô.', 'Ed. Vozes, Petrópolis, 1978']:
    ok(verso in html, f'texto preservado: {verso}')
ok(len(re.findall(r'class="pagina[ "]', html)) == 8, 'folheto Cante lá com 8 páginas')
ok(html.count('data-grupo=') == 16, '16 nomes em As vozes')

print('\nACESSIBILIDADE')
imgs = [a for t, a in tags if t == 'img']
ok(all('alt' in a for a in imgs), f'{len(imgs)} imagens com alt')
ok(all(a.get('width') and a.get('height') for a in imgs), 'imagens com largura e altura (sem salto de layout)')
ok('class="pular"' in html, 'link pular para o conteúdo')
ok('lang="pt-BR"' in html, 'idioma pt-BR')
botoes = [a for t, a in tags if t == 'button']
ok(all(a.get('type') in ('button', 'submit') for a in botoes) and sum(a.get('type') == 'submit' for a in botoes) == 1, 'botões com type explícito (um único submit, o da Carta)')
ok('prefers-reduced-motion' in css, 'CSS respeita movimento reduzido')
ok('html.js .rv' in css and '.rv{opacity:0' not in css.replace('html.js .rv{opacity:0', ''), 'conteúdo só fica oculto quando o JS está ativo')

print('\nSEGURANÇA')
blank = [a for t, a in tags if a.get('target') == '_blank']
ok(all('noopener' in a.get('rel', '') for a in blank), f'{len(blank)} links externos com rel=noopener')
ok('Content-Security-Policy' in html, 'CSP declarada')
ok(not re.search(r'\son[a-z]+="', html), 'sem handlers inline (onclick etc.)')
ok(not re.search(r'<script(?![^>]*\bsrc=)[^>]*>', html), 'sem scripts inline')
ok('youtube-nocookie.com' in open(os.path.join(RAIZ, 'assets/js/site.js'), encoding='utf-8').read(), 'vídeo via youtube-nocookie')

print('\nCARTA DA POESIA, 404 E PÁGINAS DE APOIO')
ok('id="carta-form"' in html and 'data-estado="inativo"' in html, 'formulário da Carta começa inativo')
ok(not re.search(r'id="carta-consente(-google)?"[^>]*checked', html), 'autorização nunca vem marcada')
ok('Seu melhor e-mail' in html and 'Quero receber' in html and 'Continuar com Google' in html, 'textos do formulário')
ok('privacidade/' in html, 'link para a política de privacidade')
cfg = open(os.path.join(RAIZ, 'assets/js/carta-config.js'), encoding='utf-8').read()
ok('firebase: null' in cfg and not re.search(r'private_key|service_account|re_[A-Za-z0-9]{10,}|sk_', cfg), 'config pública vazia e sem segredos')
p404 = open(os.path.join(RAIZ, '404.html'), encoding='utf-8').read()
ok('noindex' in p404 and 'http-equiv="refresh"' not in p404 and 'location' not in p404, '404 com noindex e sem redirecionamento')
ok('href="/assets/css/site.css"' in p404 and 'href="/"' in p404, '404 com caminhos absolutos e link ao início')
ok('Este verso se perdeu pelo caminho.' in p404, 'texto do 404')
for f in ['privacidade/index.html', 'carta/confirmada/index.html', 'carta/link-invalido/index.html', 'carta/cancelar/index.html']:
    ok(os.path.exists(os.path.join(RAIZ, f)), f'existe {f}')

print('\nPROPOSTA REDECOMPRAS (página não listada)')
prop = open(os.path.join(RAIZ, 'parceria-redecompras/index.html'), encoding='utf-8').read()
ok('noindex, nofollow' in prop, 'proposta com noindex, nofollow')
publicas = [os.path.join(r, a) for r, _, fs in os.walk(RAIZ) if '.git' not in r and 'parceria-redecompras' not in r for a in fs if a.endswith(('.html', '.xml', '.txt'))]
ok(not any('parceria-redecompras' in open(f, encoding='utf-8').read() for f in publicas), 'nenhuma página pública aponta para a proposta')
ok(not os.path.exists(os.path.join(RAIZ, 'parcerias')), 'caminho antigo parcerias/ removido')
todos = [os.path.join(r, a) for r, _, fs in os.walk(RAIZ) if '.git' not in r and 'vendor' not in r for a in fs if a.endswith(('.html', '.js', '.css', '.md'))]
errados = [os.path.relpath(f, RAIZ) for f in todos if re.search(r'RedeCompras|Redecompras|Rede Compras|\b(a|da|na|pela|para a) REDECOMPRAS', re.sub(r'<[^>]+>', ' ', open(f, encoding='utf-8').read()))]
ok(not errados, f'nome REDECOMPRAS em maiúsculas e no masculino {errados}')
ok(not re.search(r'Duas propostas|duas conversas', prop, re.I), 'sem linguagem de duas propostas')
ok(not re.search(r'[—–]', re.sub(r'<[^>]+>', ' ', prop + p404 + html)), 'sem travessão')

print('\nPROPOSTA CACHAÇA MATUTA (página não listada)')
mat = open(os.path.join(RAIZ, 'parceria-matuta/index.html'), encoding='utf-8').read()
ok('noindex, nofollow' in mat, 'Matuta com noindex, nofollow')
ok('og-proposta-matuta.jpg?v=3' in mat and 'Matuta + De nada em nada, tudo. | Proposta de parceria' in mat and 'og:image:width" content="1200"' in mat, 'Matuta com imagem de compartilhamento própria')
from PIL import Image as _Im
_o = os.path.join(RAIZ, 'assets/img/parceria-matuta/og-proposta-matuta.jpg')
ok(_Im.open(_o).size == (1200, 630), 'og-proposta-matuta.jpg em 1200x630')
pub2 = [os.path.join(r, a) for r, _, fs in os.walk(RAIZ) if '.git' not in r and 'parceria-matuta' not in r for a in fs if a.endswith(('.html', '.xml', '.txt'))]
ok(not any('parceria-matuta' in open(f, encoding='utf-8').read() for f in pub2), 'nenhuma página pública aponta para a proposta da Matuta')
ok(not re.search(r'[—–]', mat + open(os.path.join(RAIZ, 'assets/js/matuta.js'), encoding='utf-8').read()), 'Matuta sem travessão')
ok('Cabras do Sol' not in mat and 'Cabras' not in open(os.path.join(RAIZ, 'assets/js/matuta.js'), encoding='utf-8').read(), 'Matuta sem menção a Cabras do Sol')
ok(all(m in mat for m in ['PRONAC 258413', 'Art. 18', 'Banco do Brasil', 'R$ 865.701,10']), 'dados de segurança presentes')
ok('Aprecie com moderação' in mat, 'advertência de bebida nas peças de rede social')
_js = open(os.path.join(RAIZ, 'assets/js/matuta.js'), encoding='utf-8').read()
ok('VALOR_APROVADO = 865701.10' in _js and 'SALDO' in _js and 'Math.min(SALDO, Math.max(MIN' in _js, 'simulador vai até o saldo do projeto e não passa dele')
_gal = mat[mat.index('id="m-galeria"'):mat.index('m-galeria-nota')]
ok('lei-incentivo.png' not in _gal and 'minc-govbr.png' not in _gal, 'simulações sem misturar logos coloridos com a marca monocromática')
ok(all(os.path.exists(os.path.join(RAIZ, 'assets/img/parceria-matuta', f)) for f in ['matuta-tinta.png', 'matuta-papel.png', 'matuta-amarelo.png']), 'versões monocromáticas da marca na paleta do projeto')
ok('não gera' in _js.lower() or 'não entra na dedução' in _js, 'serviços Bourbon marcados como não dedutíveis')
ok(not re.search(r'(?i)raul|lafayette', mat + _js), 'proposta Matuta sem nome pessoal, só Bourbon Films')
ok(mat.count('31.335.460/0001-02') == 1 and _js.count('31.335.460/0001-02') == 1 and '65.711.903' not in mat + _js and 'proponente e realizadora' not in (mat + _js).lower(), 'CNPJ conferido e sem atribuição não verificada de proponente')

print('\nCOOKIES, CONSENTIMENTO E PAINEL')
def le(c): return open(os.path.join(RAIZ, c), encoding='utf-8').read()
_ck = le('assets/js/consentimento.js'); _cfg = le('assets/js/audiencia-config.js'); _priv = le('privacidade/index.html')
for pag in ('index.html', 'privacidade/index.html', '404.html'):
    t = le(pag)
    ok('consentimento.js' in t and 'audiencia-config.js' in t and 'data-preferencias-cookies' in t, f'{pag}: aviso de cookies e link no rodapé')
    ok('googletagmanager.com/gtag' not in t and 'gtag(' not in t, f'{pag}: nenhum rastreador direto no HTML')
ok("analytics_storage: 'denied'" in _ck and "ad_storage: 'denied'" in _ck, 'consentimento começa negado')
ok('allow_google_signals: false' in _ck and 'allow_ad_personalization_signals: false' in _ck, 'sinais de publicidade desligados')
ok("createElement('script')" in _ck and _ck.index("createElement('script')") > _ck.index('function liga()'), 'GA4 só é baixado dentro de liga() (após consentimento)')
ok(all(x in _ck for x in ('Aceitar todos e continuar', 'Continuar apenas com os necessários', 'Personalizar', 'Sua experiência')), 'três opções no aviso')
ok('Utilizamos cookies para melhorar sua experiência e compreender nossa audiência.' in _ck and 'Se preferir não, o site funciona igual' in _ck and 'sem identificar ninguém' not in _ck, 'frase do aviso, detalhes nas preferências e sem promessa exagerada')
ok(not re.search(r"(senha|secret|token|apiKey)\s*:", _cfg, re.I), 'configuração sem segredos')
ok('id="cookies"' in _priv and '_ga' in _priv and 'art. 7' in _priv, 'política de cookies publicada')
_ct = le('assets/js/contagem.js')
ok(all('contagem.js' in le(x) and 'contagem-poesia.bourbonfilms.workers.dev' in le(x) for x in ('index.html', 'privacidade/index.html', '404.html')) and 'setItem' not in _ct and 'cookie' not in _ct.split('*/')[1] and 'Contagem de visitas' in _priv, 'contagem sem cookies ligada, liberada na CSP e explicada na política')
ok(all('contagem.js' not in le(x) for x in ('parceria-matuta/index.html', 'parceria-redecompras/index.html')), 'páginas de proposta fora da contagem')
ok(not os.path.exists(os.path.join(RAIZ, 'painel')), 'painel de métricas fora do site público')

print('\n' + ('TODOS OS TESTES PASSARAM' if not falhas else f'FALHAS: {len(falhas)}'))
sys.exit(1 if falhas else 0)
