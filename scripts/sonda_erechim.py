#!/usr/bin/env python3
import urllib.request, json, time, re, ssl, collections, http.cookiejar
B = 'https://www.erechim.rs.gov.br:8181/sys523'
UA = 'OlhoVivoErechim/1.0 (transparencia cidada; github.com/gabrielseibel)'
def get(u, timeout=300):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'application/json, text/html'}), timeout=timeout) as r:
            b = r.read(); print(f'--- {r.status} {time.time()-t:.0f}s {len(b)/1e6:.2f}MB {u}', flush=True); return b
    except Exception as e:
        print(f'--- erro {time.time()-t:.0f}s {u}: {e}', flush=True)
h = get(f'{B}/publico/dadosPublicos.xhtml', 60)
if h:
    t = re.sub(r'<[^>]+>', ' ', h.decode('utf-8', 'replace')); t = re.sub(r'\s+', ' ', t)
    i = t.find('ntidade'); print('   ', t[max(0, i-300):i+1500])
time.sleep(5)
b = get(f'{B}/webresources/api/consultar-empenhos?ano=2026', 600)
if b:
    d = json.loads(b); L = d if isinstance(d, list) else d.get('dados') or d.get('empenhos') or d
    print('   tipo', type(d).__name__, 'n', len(L))
    if L:
        print('   campos', json.dumps(L[0], ensure_ascii=False)[:1500])
        for k in ('entidade', 'codigoEntidade', 'nomeEntidade', 'orgao'):
            if k in L[0]: print('   ', k, collections.Counter(str(x.get(k)) for x in L).most_common(10))
        tot = sum(float(x.get('valorEmpenhado') or x.get('valor') or 0) for x in L); print('   total', round(tot))
time.sleep(62)
b = get(f'{B}/webresources/api/consultar-licitacoes?ano=2026', 600)
if b:
    d = json.loads(b); print('   licitacoes n', len(d), json.dumps(d[0], ensure_ascii=False)[:600] if d else '')
h = get(f'{B}/publico/remuneracao.xhtml', 120)
if h:
    t = re.sub(r'<[^>]+>', ' ', h.decode('utf-8', 'replace')); t = re.sub(r'\s+', ' ', t); print('   ', t[:1200])
