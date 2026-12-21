import json, sys
sys.path.insert(0, 'scripts')
from receitas_siconfi import baixar
import urllib.parse, urllib.request
API = 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/msc_orcamentaria'
def total(ibge, ano, mes, tv):
    itens, off = [], 0
    while True:
        q = urllib.parse.urlencode({'id_ente': ibge, 'an_referencia': ano, 'me_referencia': mes, 'co_tipo_matriz': 'MSCC', 'classe_conta': 6, 'id_tv': tv, 'offset': off})
        with urllib.request.urlopen(f'{API}?{q}', timeout=90) as r: d = json.load(r)
        itens += d.get('items', [])
        if not d.get('hasMore'): break
        off += d.get('limit', 5000)
    s = 0
    for x in itens:
        n = str(x.get('natureza_receita') or '')
        if str(x.get('conta_contabil', '')).startswith('6212') and n and n[0] not in '789':
            s += x['valor'] * (1 if x.get('natureza_conta') == 'C' else -1)
    return round(s / 1e6, 2), len(itens)
for nome, ibge in [('Nonoai', 4312708), ('Gaurama', 4308706), ('Cordilheira', 4204350)]:
    for ano, meses in [(2024, [1, 2, 3, 12]), (2025, [1, 2, 11, 12]), (2026, [1, 2, 3])]:
        print(nome, ano, [(m, total(ibge, ano, m, 'period_change'), total(ibge, ano, m, 'ending_balance')) for m in meses], flush=True)
