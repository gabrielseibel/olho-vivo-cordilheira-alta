#!/usr/bin/env python3
import urllib.request, urllib.parse, json, zipfile, io, csv, re, subprocess, collections
H = {'Accept': 'application/json', 'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}
def get(u, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=timeout) as r:
        return r.read()
CID = {'4308706': 'Gaurama', '4312708': 'Nonoai', '4204350': 'Cordilheira Alta'}
# 1) Emendas
z = zipfile.ZipFile(io.BytesIO(get('https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO', 300)))
print('zip:', z.namelist())
nome = z.namelist()[0]
f = io.TextIOWrapper(z.open(nome), encoding='latin-1')
r = csv.reader(f, delimiter=';')
cab = next(r); print('colunas:', cab)
achados = collections.defaultdict(list)
for l in r:
    d = dict(zip(cab, l))
    cod = d.get('Código Município IBGE') or ''
    loc = (d.get('Localidade de aplicação do recurso') or '').upper()
    for k, n in CID.items():
        if cod == k or loc.startswith(n.upper() + ' '):
            achados[n].append(d)
for n, ls in achados.items():
    print(f'== {n}: {len(ls)} linhas')
    for d in ls[:4]: print('   ', {k: v for k, v in d.items() if v and k not in ('Região',)})
    print('   tipos', collections.Counter(d.get('Tipo de Emenda') for d in ls))
    print('   anos', sorted(collections.Counter(d.get('Ano da Emenda') for d in ls).items()))
# 2) SIOPE
m = get('https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/odata/').decode()
print('SIOPE recursos:', m[:1500])
for uf, mun in (('RS', 'Gaurama'), ('SC', 'Cordilheira Alta')):
    for rec in ('Indicadores_Siope', 'Indicadores'):
        u = (f"https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/odata/{rec}(Ano_Consulta=@Ano_Consulta,Num_Peri=@Num_Peri,Sig_UF=@Sig_UF)"
             f"?@Ano_Consulta=2025&@Num_Peri=6&@Sig_UF='{uf}'&$filter=" + urllib.parse.quote(f"NOM_MUNI eq '{mun}'") + "&$format=json")
        try:
            d = json.loads(get(u)); v = d.get('value', [])
            print(f'SIOPE {rec} {mun} 2025/6: {len(v)}'); [print('   ', x) for x in v[:40]]
            break
        except Exception as e:
            print(f'SIOPE {rec}: {e}')
# 3) INEP via curl
for arq in ['divulgacao_anos_iniciais_municipios_2023.zip', 'divulgacao_anos_iniciais_escolas_2023.zip', 'divulgacao_anos_iniciais_municipios_2025.zip', 'divulgacao_anos_iniciais_escolas_2025.zip']:
    p = subprocess.run(['curl', '-sSI', '--max-time', '60', f'https://download.inep.gov.br/ideb/resultados/{arq}'], capture_output=True, text=True)
    print('INEP', arq, (p.stdout.splitlines() or [''])[0], [x for x in p.stdout.splitlines() if 'ength' in x], p.stderr[:200])
# 4) Câmara votações do plenário em 2026
u = 'https://dadosabertos.camara.leg.br/api/v2/votacoes?idOrgao=180&dataInicio=2026-01-01&dataFim=2026-12-31&itens=200&ordem=DESC&ordenarPor=dataHoraRegistro'
d = json.loads(get(u)); print('votacoes plenario 2026 (1a pag):', len(d['dados']), d['dados'][:2], [l for l in d.get('links', []) if l['rel'] == 'last'])
if d['dados']:
    v = d['dados'][0]['id']
    vv = json.loads(get(f'https://dadosabertos.camara.leg.br/api/v2/votacoes/{v}/votos'))
    print('votos', v, len(vv['dados']), vv['dados'][:1])
    det = json.loads(get(f'https://dadosabertos.camara.leg.br/api/v2/votacoes/{v}'))
    print('detalhe', json.dumps(det['dados'], ensure_ascii=False)[:1200])
