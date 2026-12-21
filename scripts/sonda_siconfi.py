#!/usr/bin/env python3
"""Sonda da API do Siconfi (Tesouro Nacional): receitas das três cidades do Olho Vivo."""
import json, urllib.request, urllib.parse, collections, time

B = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt'
ENTES = {'Gaurama': 4308706, 'Nonoai': 4312708, 'Cordilheira Alta': 4204350}

def get(path, **q):
    u = f'{B}/{path}?{urllib.parse.urlencode(q)}'
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'Accept': 'application/json'}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print('   erro', u[:150], e); time.sleep(3)
    return {'items': []}

def todos(path, **q):
    out, off = [], 0
    while True:
        d = get(path, offset=off, **q)
        out += d.get('items', [])
        if not d.get('hasMore'): return out
        off += d.get('limit', 5000)

for nome, ibge in ENTES.items():
    print('=====', nome, ibge)
    for ano, mes in [(2026, 11), (2026, 10), (2025, 12)]:
        it = todos('msc_orcamentaria', id_ente=ibge, an_referencia=ano, me_referencia=mes, co_tipo_matriz='MSCC', classe_conta=6, id_tv='period_change')
        print(f' MSC {ano}-{mes}: {len(it)} linhas')
        if not it: continue
        print('  chaves', list(it[0].keys()))
        print('  contas', collections.Counter(x['conta_contabil'][:7] for x in it).most_common(8))
        rec = [x for x in it if str(x['conta_contabil']).startswith('6212') and x.get('natureza_receita')]
        soma = collections.defaultdict(float)
        for x in rec:
            v = x['valor'] * (1 if x['natureza_conta'] == 'C' else -1)
            soma[str(x['natureza_receita'])] += v
        print('  receita realizada no mês (6212) por natureza:', len(soma))
        for k, v in sorted(soma.items(), key=lambda kv: -abs(kv[1]))[:25]: print('   ', k, round(v, 2))
        print('  exemplo', json.dumps(rec[0], ensure_ascii=False) if rec else '-')
        break
    r = todos('rreo', an_exercicio=2026, nr_periodo=5, co_tipo_demonstrativo='RREO', no_anexo='RREO-Anexo 01', co_esfera='M', id_ente=ibge)
    print(' RREO 2026 5º bim anexo 01:', len(r))
    for x in r[:60]:
        if 'Realizad' in x.get('coluna', '') or 'até o Bimestre' in x.get('coluna', ''):
            print('   ', x.get('cod_conta'), '|', x.get('conta'), '|', x.get('coluna'), '|', x.get('valor'))
