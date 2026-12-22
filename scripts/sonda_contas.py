#!/usr/bin/env python3
import json, urllib.request, urllib.parse, collections
B = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt'
def todos(path, **q):
    out, off = [], 0
    while True:
        u = f'{B}/{path}?{urllib.parse.urlencode({**q, "offset": off})}'
        with urllib.request.urlopen(u, timeout=120) as r: d = json.load(r)
        out += d.get('items', [])
        if not d.get('hasMore'): return out
        off += d.get('limit', 5000)
for nome, ibge in [('Gaurama', 4308706), ('Nonoai', 4312708), ('Cordilheira', 4204350)]:
    print('=========', nome, flush=True)
    for ano in (2025, 2026):
        ent = todos('extrato_entregas', id_ente=ibge, an_referencia=ano)
        c = collections.Counter((x.get('entregavel'), x.get('periodicidade')) for x in ent)
        print(f' entregas {ano}:', dict(c))
        print('   ex:', [ {k: x[k] for k in x if k in ('entregavel','periodo','data_status','status_relatorio','forma_envio','tipo_relatorio')} for x in ent if 'MSC' not in (x.get('entregavel') or '')][:6])
    it = todos('rreo', an_exercicio=2025, nr_periodo=6, co_tipo_demonstrativo='RREO', id_ente=ibge)
    print(' rreo 2025/6 sem filtro de anexo:', len(it), sorted(collections.Counter(x['anexo'] for x in it).items()))
    it = todos('rreo', an_exercicio=2026, nr_periodo=5, co_tipo_demonstrativo='RREO', id_ente=ibge)
    print(' rreo 2026/5:', len(it), sorted(collections.Counter(x['anexo'] for x in it).items()))
    for per in [('Q', 3), ('S', 2), ('Q', 2)]:
        for ano in (2025, 2026):
            it = todos('rgf', an_exercicio=ano, in_periodicidade=per[0], nr_periodo=per[1], co_tipo_demonstrativo='RGF', co_poder='E', id_ente=ibge)
            if it: print(f' rgf {ano} {per}:', len(it), sorted(collections.Counter(x['anexo'] for x in it).items()))
    # MSC despesa: contas 622 (execução da despesa) em outubro de 2025
    it = todos('msc_orcamentaria', id_ente=ibge, an_referencia=2025, me_referencia=12, co_tipo_matriz='MSCC', classe_conta=6, id_tv='ending_balance')
    desp = [x for x in it if str(x.get('conta_contabil','')).startswith('6221304')]
    print(' msc dez/2025 linhas', len(it), 'contas 6221304 (pago?)', len(desp))
    if desp: print('   campos', {k: desp[0][k] for k in desp[0]})
    cont = collections.Counter(str(x.get('conta_contabil'))[:7] for x in it)
    print('   contas', sorted(cont.items())[:40])
    soma = collections.defaultdict(float)
    for x in it:
        cc = str(x.get('conta_contabil'))
        if cc.startswith('62213'):
            v = x['valor'] * (1 if x.get('natureza_conta') == 'C' else -1)
            soma[(cc[:9], x.get('funcao'), str(x.get('natureza_despesa'))[:2])] += v
    for k, v in sorted(soma.items(), key=lambda kv: -abs(kv[1]))[:30]: print('   ', k, round(v))
