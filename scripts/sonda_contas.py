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
def dump(it, filtro=None, n=80):
    for x in it[:2000]:
        if filtro and not filtro(x): continue
        print(f'    {x.get("anexo")} | {x.get("cod_conta")} | {(x.get("conta") or "")[:95]} | {(x.get("coluna") or "")[:55]} | {x.get("valor")}')
        n -= 1
        if n <= 0: break
for nome, ibge in [('Gaurama', 4308706), ('Nonoai', 4312708), ('Cordilheira', 4204350)]:
    print('=========', nome, flush=True)
    for tipo in ['RREO Simplificado', 'RREO']:
        it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo=tipo, id_ente=ibge)
        print(f' {tipo} 2025/6:', len(it), sorted(collections.Counter(x['anexo'] for x in it).items()))
        if it and tipo == 'RREO Simplificado' or (tipo == 'RREO' and nome == 'Cordilheira'):
            dump(it, lambda x: x['anexo'] in ('RREO-Anexo 14', 'RREO Simplificado-Anexo 14') or 'Simplificado' in x['anexo'] or x['anexo'] == 'RREO-Anexo 14', 120)
    for tipo in ['RGF Simplificado', 'RGF']:
        for per in [('S', 2), ('Q', 3)]:
            it = todos('rgf', an_exercicio=2025, in_periodicidade=per[0], nr_periodo=per[1], co_tipo_demonstrativo=tipo, co_poder='E', id_ente=ibge)
            if it:
                print(f' {tipo} 2025 {per}:', len(it), sorted(collections.Counter(x['anexo'] for x in it).items()))
                dump(it, lambda x: 'PESSOAL' in (x.get('conta') or '').upper() or 'LÍQUIDA' in (x.get('conta') or '').upper(), 25)
    it = todos('dca', an_exercicio=2025, no_anexo='DCA-Anexo I-E', id_ente=ibge)
    print(' DCA I-E 2025:', len(it), sorted(collections.Counter(x.get('coluna') for x in it).items())[:12])
    fun = [x for x in it if x.get('coluna') == 'Despesas Empenhadas' and len((x.get('cod_conta') or '')) <= 4 or ((x.get('conta') or '')[:2].isdigit() and ' - ' in (x.get('conta') or '')[:6] and x.get('coluna') == 'Despesas Empenhadas')]
    for x in it[:400]:
        c = x.get('conta') or ''
        if x.get('coluna') == 'Despesas Empenhadas' and c[:2].isdigit() and c[2:5] == ' - ':
            print(f'    {x.get("cod_conta")} | {c[:70]} | {x.get("valor")}')
