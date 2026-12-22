#!/usr/bin/env python3
import urllib.request, urllib.parse
H = {'Accept': '*/*', 'User-Agent': 'olho-vivo (projeto civico; github.com/gabrielseibel)'}
def ver(rot, u, n=700, metodo='GET'):
    try:
        req = urllib.request.Request(u, headers=H, method=metodo)
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read(n) if metodo == 'GET' else b''
            print(f'--- {rot}: {r.status} {r.headers.get("Content-Type")} len={r.headers.get("Content-Length")} final={r.geturl()[:150]}\n    {b[:n]!r}', flush=True)
    except urllib.error.HTTPError as e:
        print(f'--- {rot}: HTTP {e.code} {e.read(200)!r}', flush=True)
    except Exception as e:
        print(f'--- {rot}: erro {e}', flush=True)
ver('portal download emendas', 'https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO', 300, 'HEAD')
ver('portal download emendas GET', 'https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO', 200)
ver('portal download emendas docs', 'https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares-documentos', 300)
ver('portal pagina emendas', 'https://portaldatransparencia.gov.br/emendas', 200)
ver('siope metadata', 'https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/odata/$metadata', 3000)
ver('inep ideb mun AI 2023', 'https://download.inep.gov.br/ideb/resultados/divulgacao_anos_iniciais_municipios_2023.zip', 0, 'HEAD')
ver('inep ideb esc AI 2023', 'https://download.inep.gov.br/ideb/resultados/divulgacao_anos_iniciais_escolas_2023.zip', 0, 'HEAD')
ver('camara deputados', 'https://dadosabertos.camara.leg.br/api/v2/deputados?siglaUf=RS&itens=2', 500)
ver('tesouro transparente emendas', 'https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=83e419da-1552-46bf-bfc3-05160b2c46c9', 2500)
ver('tse ckan', 'https://dadosabertos.tse.jus.br/api/3/action/package_show?id=candidatos-2024', 300)
ver('siconfi', 'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/entes?id_ente=4308706', 200)
