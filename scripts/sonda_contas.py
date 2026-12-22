#!/usr/bin/env python3
import json, urllib.request, urllib.parse
B = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt'
def todos(path, **q):
    out, off = [], 0
    while True:
        u = f'{B}/{path}?{urllib.parse.urlencode({**q, "offset": off})}'
        with urllib.request.urlopen(u, timeout=90) as r: d = json.load(r)
        out += d.get('items', [])
        if not d.get('hasMore'): return out
        off += d.get('limit', 5000)
for nome, ibge in [('Gaurama', 4308706), ('Nonoai', 4312708), ('Cordilheira', 4204350)]:
    print('=========', nome, flush=True)
    ent = todos('extrato_entregas', id_ente=ibge, an_referencia=2026)
    print(' entregas 2026:', sorted({(x.get('entregavel'), x.get('periodicidade'), x.get('periodo')) for x in ent})[:30])
    for anexo in ['RREO-Anexo 01', 'RREO-Anexo 08', 'RREO-Anexo 12', 'RREO-Anexo 02']:
        it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo='RREO', no_anexo=anexo, co_esfera='M', id_ente=ibge)
        print(f' {anexo} 2025/6: {len(it)} linhas; colunas: {sorted({x["coluna"] for x in it})[:14]}')
        chave = {'RREO-Anexo 01': ('INVESTIMENTO', 'DESPESAS CORRENTES', 'DESPESAS DE CAPITAL', 'TOTAL DAS DESPESAS', 'TOTAL DAS RECEITAS'), 'RREO-Anexo 08': ('PERCENTUAL', 'APLICA'), 'RREO-Anexo 12': ('PERCENTUAL', 'APLICADO'), 'RREO-Anexo 02': ('URBANISMO', 'SAÚDE', 'EDUCAÇÃO', 'TRANSPORTE', 'AGRICULTURA', 'ASSISTÊNCIA', 'ADMINISTRA')}[anexo]
        vistos = 0
        for x in it:
            if any(k in (x.get('conta') or '').upper() for k in chave) and vistos < 25:
                print(f'    {x.get("cod_conta")} | {x.get("conta")[:90]} | {x.get("coluna")[:60]} | {x.get("valor")}'); vistos += 1
    for per, nr in [('Q', 3), ('S', 2)]:
        it = todos('rgf', an_exercicio=2025, in_periodicidade=per, nr_periodo=nr, co_tipo_demonstrativo='RGF', no_anexo='RGF-Anexo 01', co_esfera='M', co_poder='E', id_ente=ibge)
        print(f' RGF anexo 01 2025 {per}{nr}: {len(it)}')
        for x in it:
            c = (x.get('conta') or '').upper()
            if 'DESPESA TOTAL COM PESSOAL' in c or 'LIMITE' in c or 'RECEITA CORRENTE LÍQUIDA' in c or '% ' in c:
                print(f'    {x.get("cod_conta")} | {x.get("conta")[:90]} | {x.get("coluna")[:50]} | {x.get("valor")}')
