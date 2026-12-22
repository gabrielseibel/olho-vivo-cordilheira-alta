#!/usr/bin/env python3
import urllib.request, io, csv
H = {'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}
for arq in ['votacoes/csv/votacoes-2026.csv', 'votacoesVotos/csv/votacoesVotos-2026.csv', 'votacoesObjetos/csv/votacoesObjetos-2026.csv', 'votacoesOrientacoes/csv/votacoesOrientacoes-2026.csv']:
    u = f'https://dadosabertos.camara.leg.br/arquivos/{arq}'
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=120) as r:
            print('---', arq, r.status, r.headers.get('Content-Length'))
            t = r.read(3000).decode('utf-8', 'replace').splitlines()
            print('   ', t[0][:600]); print('   ', t[1][:600] if len(t) > 1 else '')
    except Exception as e:
        print('---', arq, 'erro', e)
