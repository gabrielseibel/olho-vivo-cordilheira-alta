#!/usr/bin/env python3
import json, urllib.request, urllib.parse, collections
B = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt'
def todos(path, **q):
    out, off = [], 0
    while True:
        u = f'{B}/{path}?{urllib.parse.urlencode({**q, "offset": off})}'
        try:
            with urllib.request.urlopen(u, timeout=120) as r: d = json.load(r)
        except Exception as e:
            print('   erro', path, q, e); return out
        out += d.get('items', [])
        if not d.get('hasMore'): return out
        off += d.get('limit', 5000)
def p(x): print(f'    {x.get("cod_conta")} | {(x.get("conta") or "")[:80]} | {(x.get("coluna") or "")[:50]} | {x.get("valor")}')
TIPOS = {'Gaurama': ('RREO Simplificado', 'RGF Simplificado', 'S'), 'Nonoai': ('RREO Simplificado', 'RGF Simplificado', 'S'), 'Cordilheira': ('RREO', 'RGF', 'Q')}
for nome, ibge in [('Nonoai', 4312708), ('Gaurama', 4308706), ('Cordilheira', 4204350)]:
    tr, tg, per = TIPOS[nome]
    print('=========', nome, flush=True)
    for ano in (2024, 2026):
        for nr in range(6, 0, -1):
            it = todos('rreo', an_exercicio=ano, nr_periodo=nr, co_tipo_demonstrativo=tr, no_anexo='RREO-Anexo 14', id_ente=ibge)
            if it: print(f' rreo {ano}: último bimestre {nr}'); break
        for nr in range(3, 0, -1):
            it = todos('rgf', an_exercicio=ano, in_periodicidade=per, nr_periodo=nr, co_tipo_demonstrativo=tg, no_anexo='RGF-Anexo 01', co_poder='E', id_ente=ibge)
            if it: print(f' rgf {ano}: último período {per}{nr}'); break
    it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo=tr, no_anexo='RREO-Anexo 14', id_ente=ibge)
    print(' anexo 14 (MDE/saúde/pessoal):')
    for x in it:
        if any(k in x['cod_conta'] for k in ('Minimo', 'Saude', 'FUNDEB', 'Pessoal', 'Ensino')): p(x)
    it = todos('rgf', an_exercicio=2025, in_periodicidade=per, nr_periodo=2 if per == 'S' else 3, co_tipo_demonstrativo=tg, no_anexo='RGF-Anexo 01', co_poder='E', id_ente=ibge)
    print(' rgf anexo 01 (sem colunas mensais):')
    for x in it:
        if '<MR' not in (x.get('coluna') or '') and 'Ativo' not in x['cod_conta'] and 'Inativo' not in x['cod_conta']: p(x)
    if nome != 'Nonoai': continue
    it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo=tr, no_anexo='RREO-Anexo 01', id_ente=ibge)
    print(' anexo 01 despesas (até o bimestre):')
    for x in it:
        if 'Despesa' in x['cod_conta'] or 'Investimento' in x['cod_conta'] or 'Inversoes' in x['cod_conta'] or 'Amortizacao' in x['cod_conta']:
            if 'ATÉ O BIMESTRE' in (x.get('coluna') or '') and ('EMPENHADAS' in x['coluna'] or 'LIQUIDADAS' in x['coluna']): p(x)
    it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo=tr, no_anexo='RREO-Anexo 02', id_ente=ibge)
    print(' anexo 02 colunas:', sorted({x['coluna'] for x in it}))
    print(' anexo 02 contas:', collections.Counter(x['cod_conta'] for x in it).most_common(8))
    for x in it:
        if x['coluna'].startswith('DESPESAS EMPENHADAS ATÉ'): p(x)
