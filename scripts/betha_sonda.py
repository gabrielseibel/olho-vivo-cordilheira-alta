#!/usr/bin/env python3
"""Sonda do Portal da Transparência da Betha (Cordilheira Alta): baixa os arquivos de Dados Abertos e a
exportação em CSV de uma consulta, como uma pessoa faria no navegador, e mostra o formato. Não grava no repositório."""
import json, os, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORTAL = 'U_tsaS4lV_xRP5qIKLZR0w=='
BASE = f'https://transparencia.betha.cloud/#/{PORTAL}'
SAIDA = Path('/tmp/betha'); SAIDA.mkdir(exist_ok=True)


def mostrar(arq):
    b = arq.read_bytes()
    print(f'  arquivo {arq.name}: {len(b)} bytes')
    t = b[:200000].decode('utf-8', 'replace')
    try:
        d = json.loads(b.decode('utf-8'))
        lista = d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), [d])
        print('  registros:', len(lista), '| tipo raiz:', type(d).__name__, '| chaves raiz:', list(d.keys())[:10] if isinstance(d, dict) else '')
        for r in lista[:2]:
            print('  ', json.dumps(r, ensure_ascii=False)[:2500])
    except Exception:
        print('  ', t[:2500])


def baixar_dado_aberto(page, nome, ano='2026', formato='json'):
    print(f'== Dados abertos: {nome} ({ano}, {formato})')
    page.goto(f'{BASE}/dados-abertos', wait_until='networkidle')
    page.wait_for_selector('main h4', timeout=60000)
    for h in page.locator('main h4').all():
        h.click(); page.wait_for_timeout(500)
    page.wait_for_timeout(1500)
    card = page.locator('main div', has_text=re.compile(rf'CONSULTA\s*{re.escape(nome)}\s*ÚLTIMA', re.I)).last
    card.get_by_text(re.compile('baixar arquivo', re.I)).first.click()
    modal = page.locator('.modal:visible').last
    modal.wait_for(timeout=20000)
    print('  modal:', modal.inner_text().replace('\n', ' | ')[:400])
    modal.locator(f'input[value="{formato}"]').check(force=True)
    sel = modal.locator('select')
    for i in range(sel.count()):
        opcoes = sel.nth(i).locator('option').all_inner_texts()
        alvo = next((o for o in opcoes if o.strip() == ano), None)
        if alvo:
            sel.nth(i).select_option(label=alvo)
    with page.expect_download(timeout=300000) as d:
        modal.get_by_text(re.compile('baixar arquivo', re.I)).last.click()
    arq = SAIDA / f'{nome[:30].replace(" ", "_")}-{ano}.{formato}'
    d.value.save_as(arq)
    mostrar(arq)


def exportar_consulta(page, consulta, nome):
    print(f'== Consulta {consulta} ({nome}): exportação CSV')
    page.goto(f'{BASE}/consulta/{consulta}', wait_until='networkidle')
    page.wait_for_timeout(4000)
    print('  filtros:', page.locator('main').inner_text().replace('\n', ' | ')[:600])
    page.locator('main [title="Opções de formato de arquivo"]').first.click()
    page.wait_for_timeout(800)
    with page.expect_download(timeout=300000) as d:
        page.locator('.dropdown-menu:visible').get_by_text('CSV', exact=True).first.click()
    arq = SAIDA / f'consulta-{consulta}.csv'
    d.value.save_as(arq)
    mostrar(arq)


with sync_playwright() as p:
    nav = p.chromium.launch()
    ctx = nav.new_context(locale='pt-BR', viewport={'width': 1400, 'height': 1000}, accept_downloads=True)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    vistos = set()
    def resposta(r):
        u = r.url
        if 'api.transparencia.betha.cloud' in u or 'dados.transparencia.betha.cloud' in u:
            chave = re.sub(r'\d{6,}', 'N', u.split('?')[0])
            if chave in vistos: return
            vistos.add(chave)
            try: corpo = r.text()[:600]
            except Exception: corpo = ''
            print(f'   [api] {r.request.method} {r.status} {u[:160]} :: {corpo[:400]!r}')
    page.on('response', resposta)
    page.on('requestfailed', lambda r: print('   [falhou]', r.url[:150], r.failure))
    page.on('console', lambda m: m.type in ('error', 'warning') and print('   [console]', m.text[:200]))
    page.on('framenavigated', lambda f: f == page.main_frame and print('   [nav]', f.url[:160]))
    page.goto(BASE, wait_until='load')
    for i in range(6):
        page.wait_for_timeout(5000)
        print(f'  diag {i}: url={page.url[:120]} titulo={page.title()!r} corpo={page.locator("body").inner_text()[:300]!r}')
    page.screenshot(path='/tmp/betha/inicio.png')
    for nome in ['Execução Detalhada de Despesas', 'Contratos', 'Despesas de Diárias e Viagens', 'Compras Diretas']:
        try:
            baixar_dado_aberto(page, nome)
        except Exception as e:
            print('  ✖', nome, str(e)[:300])
    for consulta, nome in [('406804', 'Servidores e Remunerações'), ('31311', 'Processos Licitatórios')]:
        try:
            exportar_consulta(page, consulta, nome)
        except Exception as e:
            print('  ✖', nome, str(e)[:300])
    nav.close()
