#!/usr/bin/env python3
"""Sonda de fontes oficiais para obras, emendas e eleitos nas três cidades."""
import json, urllib.request, urllib.parse, zipfile, io, csv, sys

CID = {'Gaurama': (4308706, 'RS', 'GAURAMA'), 'Nonoai': (4312708, 'RS', 'NONOAI'), 'Cordilheira Alta': (4204350, 'SC', 'CORDILHEIRA ALTA')}
H = {'Accept': 'application/json', 'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}

def get(u, raw=False, timeout=90):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=timeout) as r:
            b = r.read()
            return (r.status, b if raw else b.decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        return (e.code, e.read()[:300].decode('utf-8', 'replace'))
    except Exception as e:
        return (0, str(e)[:200])

def show(rot, u, n=900):
    st, t = get(u)
    print(f'--- {rot}: {st} {u[:170]}\n    {t[:n]!r}', flush=True)
    return st, t

# 1) Obrasgov.br (projetos de investimento com dinheiro federal)
for nome, (ibge, uf, nm) in CID.items():
    show(f'obrasgov {nome}', f'https://api.obrasgov.gestao.gov.br/obrasgov/api/projeto-investimento?uf={uf}&pagina=0&tamanhoDaPagina=3', 600)
    break
show('obrasgov municipio param', 'https://api.obrasgov.gestao.gov.br/obrasgov/api/projeto-investimento?codigoMunicipio=4308706&pagina=0&tamanhoDaPagina=5', 1500)
show('obrasgov api-docs', 'https://api.obrasgov.gestao.gov.br/obrasgov/api/v3/api-docs', 3000)

# 2) TransfereGov: transferências especiais (emendas pix)
base = 'https://api.transferegov.gestao.gov.br/transferenciasespeciais'
show('tg especiais raiz', base + '/', 1500)
for nome, (ibge, uf, nm) in CID.items():
    q = urllib.parse.quote(f'*{nm}*')
    show(f'tg especiais {nome}', f'{base}/plano_acao_especial?nome_beneficiario_plano_acao=ilike.{q}&uf_beneficiario_plano_acao=eq.{uf}&limit=3', 1800)

# 3) TransfereGov: fundo a fundo e convênios (Siconv) — raízes
for b in ['https://api.transferegov.gestao.gov.br/fundoafundo/', 'https://api.transferegov.gestao.gov.br/ted/', 'https://api.transferegov.gestao.gov.br/siconv/']:
    show('tg raiz', b, 800)

# 4) PNCP contratações por município (órgão) — contratos
show('pncp contratos Gaurama', 'https://pncp.gov.br/api/consulta/v1/contratos?dataInicial=20260101&dataFinal=20261220&codigoMunicipioIbge=4308706&pagina=1&tamanhoPagina=10', 1500)

# 5) TSE dados abertos (CDN): tamanho dos arquivos de 2024
for arq in ['consulta_cand/consulta_cand_2024.zip', 'bem_candidato/bem_candidato_2024.zip', 'votacao_candidato_munzona/votacao_candidato_munzona_2024.zip', 'prestacao_contas/prestacao_de_contas_eleitorais_candidatos_2024.zip']:
    u = f'https://cdn.tse.jus.br/estatistica/sead/odsele/{arq}'
    try:
        req = urllib.request.Request(u, method='HEAD', headers=H)
        with urllib.request.urlopen(req, timeout=60) as r:
            print('--- tse', arq, r.status, r.headers.get('Content-Length'), flush=True)
    except Exception as e:
        print('--- tse', arq, 'erro', e, flush=True)

# 6) INEP IDEB / escolas: API de dados abertos do INEP? (teste simples)
show('ibge localidades', 'https://servicodados.ibge.gov.br/api/v1/localidades/municipios/4308706', 400)
show('portal transparencia (sem chave)', 'https://api.portaldatransparencia.gov.br/api-de-dados/emendas?codigoIbge=4308706&pagina=1', 400)
