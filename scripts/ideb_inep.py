#!/usr/bin/env python3
"""Ideb das escolas e da rede da cidade, pelas planilhas de resultados do Inep (divulgação de 2025):

  divulgacao_anos_iniciais_escolas_2025.zip, divulgacao_anos_finais_escolas_2025.zip, divulgacao_ensino_medio_escolas_2025.zip
  divulgacao_anos_iniciais_municipios_2025.zip, divulgacao_anos_finais_municipios_2025.zip, divulgacao_ensino_medio_municipios_2025.zip

Fonte: https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados
O servidor do Inep recusa downloads de servidores, então os arquivos são baixados num computador comum.
O Ideb sai a cada dois anos; o próximo (2027) chega em 2028.

Grava ingest/cache/ideb/ideb.json. Uso: python3 scripts/ideb_inep.py --zips PASTA [--ibge 4308706]
"""
import argparse, io, json, re, sys, zipfile
from datetime import date
from pathlib import Path

import openpyxl

ETAPAS = {'anos_iniciais': 'Anos iniciais (1º ao 5º ano)', 'anos_finais': 'Anos finais (6º ao 9º ano)', 'ensino_medio': 'Ensino médio'}
FONTE = 'Inep/MEC: resultados do Ideb por escola e por município (2005 a 2025)'


def do_config():
    t = Path('ingest/config.ts').read_text(encoding='utf-8')
    return re.search(r"ibge:\s*'(\d{7})'", t)[1]


def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    s = str(v).strip().replace(',', '.')
    try:
        return round(float(s), 2)
    except ValueError:
        return None  # "-", "ND", "*" e afins: sem resultado


def planilha(z):
    nome = next(n for n in z.namelist() if n.lower().endswith(('.xlsx', '.xls')))
    wb = openpyxl.load_workbook(io.BytesIO(z.read(nome)), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    cab = None
    for row in ws.iter_rows(values_only=True):
        cels = [str(c).strip() if c is not None else '' for c in row]
        if cab is None:
            if 'CO_MUNICIPIO' in cels:
                cab = cels
            continue
        if not any(cels):
            continue
        yield dict(zip(cab, row))


def serie(r, prefixo):
    out = {}
    for k, v in r.items():
        m = re.fullmatch(prefixo + r'_(\d{4})', k or '')
        if m and num(v) is not None:
            out[m[1]] = num(v)
    return dict(sorted(out.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zips', required=True)
    ap.add_argument('--ibge')
    ap.add_argument('--saida', default='ingest/cache/ideb/ideb.json')
    a = ap.parse_args()
    ibge = a.ibge or do_config()
    pasta = Path(a.zips)
    escolas, rede = [], {}
    for etapa in ETAPAS:
        for tipo in ('escolas', 'municipios'):
            arq = next(iter(sorted(pasta.glob(f'divulgacao_{etapa}_{tipo}_*.zip'))), None)
            if not arq:
                print(f'falta divulgacao_{etapa}_{tipo}_*.zip', file=sys.stderr)
                continue
            for r in planilha(zipfile.ZipFile(arq)):
                if str(r.get('CO_MUNICIPIO') or '').split('.')[0] != ibge:
                    continue
                obs = serie(r, 'VL_OBSERVADO')
                ult = max(obs) if obs else None
                item = {
                    'etapa': etapa,
                    'rede': str(r.get('REDE') or '').strip().capitalize(),
                    'ideb': obs,
                    'metas': serie(r, 'VL_PROJECAO'),
                    'aprovacao': num(r.get(f'VL_INDICADOR_REND_{ult}')) if ult else None,
                    'nota': num(r.get(f'VL_NOTA_MEDIA_{ult}')) if ult else None,
                }
                if tipo == 'escolas':
                    item.update({'id': str(r.get('ID_ESCOLA') or '').split('.')[0], 'nome': str(r.get('NO_ESCOLA') or '').strip()})
                    escolas.append(item)
                else:
                    rede.setdefault(etapa, []).append(item)
    if not escolas and not rede:
        sys.exit(f'nada do município {ibge} nas planilhas')
    out = Path(a.saida)
    out.parent.mkdir(parents=True, exist_ok=True)
    d = {'versao': 1, 'ibge': ibge, 'fonte': FONTE, 'baixadoEm': date.today().isoformat(), 'etapas': ETAPAS,
         'redes': rede, 'escolas': escolas}
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{ibge}: {len(escolas)} resultados de escolas; redes: '
          + '; '.join(f"{e}: " + ', '.join(f"{x['rede']} {list(x['ideb'].items())[-1] if x['ideb'] else '—'}" for x in v) for e, v in rede.items()))


if __name__ == '__main__':
    main()
