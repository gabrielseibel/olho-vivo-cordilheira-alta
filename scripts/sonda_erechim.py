#!/usr/bin/env python3
import urllib.request, json, time, re, urllib.parse
UA = 'OlhoVivoErechim/1.0 (transparencia cidada; github.com/gabrielseibel)'
def get(u, timeout=120, n=None):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=timeout) as r:
            b = r.read(n) if n else r.read(); print(f'--- {r.status} {time.time()-t:.0f}s {len(b)/1e6:.2f}MB {u[:160]}', flush=True); return b
    except Exception as e:
        print(f'--- erro {time.time()-t:.0f}s {u[:160]}: {e}', flush=True)
for host in ['https://www.erechim.rs.gov.br:8181/sys523/publico/index.xhtml', 'http://www.erechim.rs.gov.br:8080/sys530/publico/index.xhtml', 'https://www.pmerechim.rs.gov.br/']:
    get(host, 40, 200)
b = get('https://dados.tce.rs.gov.br/api/3/action/package_search?q=erechim&rows=50')
if b:
    d = json.loads(b)['result']
    print('   total', d['count'])
    for p in d['results']:
        print('   PKG', p['name'], '|', p['title'], '|', len(p.get('resources', [])))
        for r in p.get('resources', [])[:40]:
            print('      ', r.get('name'), '|', r.get('format'), '|', r.get('url'))
b = get('https://dados.tce.rs.gov.br/api/3/action/package_list')
if b:
    L = json.loads(b)['result']; print('   pacotes', len(L), [x for x in L if 'erechim' in x or 'despesa' in x or 'empenho' in x][:40], L[:30])
