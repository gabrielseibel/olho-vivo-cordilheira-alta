#!/usr/bin/env python3
import urllib.request, urllib.parse, json, time
H = {'Accept': 'application/json', 'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}
def get(u, timeout=90):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=timeout) as r:
            b = r.read(); print(f'   {r.status} {time.time()-t:.1f}s {len(b)}B {u[:140]}', flush=True); return json.loads(b)
    except urllib.error.HTTPError as e:
        print(f'   HTTP {e.code} {time.time()-t:.1f}s {u[:140]} {e.read(400)!r}', flush=True)
    except Exception as e:
        print(f'   erro {e} {time.time()-t:.1f}s {u[:140]}', flush=True)
C = 'https://dadosabertos.camara.leg.br/api/v2'
for q in ['votacoes?dataInicio=2026-12-01&dataFim=2026-12-20&itens=200',
          'votacoes?idOrgao=180&dataInicio=2026-10-01&dataFim=2026-12-20&itens=200',
          'votacoes?siglaOrgao=PLEN&dataInicio=2026-01-01&dataFim=2026-03-31&itens=200',
          'votacoes?idOrgao=180&dataInicio=2026-01-01&dataFim=2026-06-30&itens=200&pagina=1']:
    d = get(f'{C}/{q}', 120)
    if d:
        print('     n', len(d['dados']), 'links', [l['href'][-80:] for l in d.get('links', []) if l['rel'] in ('next', 'last')])
        if d['dados']: print('     ex', json.dumps(d['dados'][0], ensure_ascii=False)[:700])
d = get(f'{C}/deputados?nome=' + urllib.parse.quote('Afonso Hamm'))
print(d and d['dados'][:1])
d = get(f'{C}/deputados?nome=' + urllib.parse.quote('Pompeo de Mattos'))
print(d and d['dados'][:1])
d = get('https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json', 60)
if d:
    ps = d['ListaParlamentarEmExercicio']['Parlamentares']['Parlamentar']
    print('senado', len(ps), [ (p['IdentificacaoParlamentar']['NomeParlamentar'], p['IdentificacaoParlamentar'].get('SiglaPartidoParlamentar'), p['IdentificacaoParlamentar'].get('UfParlamentar')) for p in ps if p['IdentificacaoParlamentar'].get('UfParlamentar') in ('RS','SC')])
