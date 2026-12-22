#!/usr/bin/env python3
import urllib.request, urllib.parse, json, zipfile, io, csv, re, subprocess, collections
H = {'Accept': 'application/json', 'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}
def get(u, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=timeout) as r:
        return r.read()
NOMES = ('GAURAMA', 'NONOAI', 'CORDILHEIRA ALTA')
z = zipfile.ZipFile(io.BytesIO(get('https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO', 300)))
for arq in z.namelist():
    if arq == 'EmendasParlamentares.csv': continue
    f = io.TextIOWrapper(z.open(arq), encoding='latin-1'); r = csv.reader(f, delimiter=';')
    cab = next(r); print(f'===== {arq}\n colunas: {cab}', flush=True)
    cont = collections.Counter(); ex = collections.defaultdict(list); n = 0
    for l in r:
        n += 1
        s = ';'.join(l).upper()
        for nm in NOMES:
            if re.search(r'(^|[;\s-])' + nm + r'([;\s/-]|$)', s):
                cont[nm] += 1
                if len(ex[nm]) < 3: ex[nm].append({k: v for k, v in zip(cab, l) if v})
    print(f' linhas {n}; por cidade {dict(cont)}')
    for nm, xs in ex.items():
        for x in xs: print('   ', nm, x)
# INEP: cadeia de certificados
p = subprocess.run('echo | openssl s_client -connect download.inep.gov.br:443 -servername download.inep.gov.br -showcerts 2>/dev/null | openssl x509 -noout -issuer -subject -ext authorityInfoAccess', shell=True, capture_output=True, text=True)
print('INEP cert:', p.stdout, p.stderr[:300])
# Câmara
for u in ['https://dadosabertos.camara.leg.br/api/v2/votacoes?idOrgao=180&dataInicio=2026-11-01&dataFim=2026-12-20&itens=100',
          'https://dadosabertos.camara.leg.br/api/v2/votacoes?siglaOrgao=PLEN&dataInicio=2026-11-01&dataFim=2026-12-20',
          'https://dadosabertos.camara.leg.br/api/v2/votacoes?dataInicio=2026-11-01&dataFim=2026-12-20']:
    try:
        d = json.loads(get(u)); print('camara ok', u, len(d['dados']), json.dumps(d['dados'][:2], ensure_ascii=False)[:900])
        if d['dados']:
            for v in d['dados'][:30]:
                vv = json.loads(get(f'https://dadosabertos.camara.leg.br/api/v2/votacoes/{v["id"]}/votos'))
                if vv['dados']:
                    print('votos', v['id'], len(vv['dados']), json.dumps(vv['dados'][:1], ensure_ascii=False)[:600]); break
        break
    except urllib.error.HTTPError as e:
        print('camara', e.code, u, e.read(300))
