#!/usr/bin/env python3
"""Converte os arquivos baixados do Portal da Transparência da Betha (Cordilheira Alta) para o cache do site.

O portal bloqueia acesso de servidores (o GitHub recebe 403), então os arquivos são baixados num navegador
comum, na página "Dados abertos" (botão "Baixar arquivo", formato JSON) e na consulta "Servidores e
Remunerações" (exportação CSV, uma competência por vez). Esta etapa guarda só o que o site usa.

Uso:
    python3 scripts/betha_compactar.py --bruto /caminho/dos/downloads

Arquivos esperados em --bruto (nomes livres; o tipo é reconhecido pelo conteúdo do nome):
    execucao-AAAA.json   Execução Detalhada de Despesas (31268) do ano
    contratos-AAAA.json  Contratos (31381) do ano
    diarias.json         Despesas de Diárias e Viagens (31348), categoria "Diária" (todos os anos)
    cordilheira-folha-AAAA-MM.csv  Servidores e Remunerações (406804) da competência

Saída em ingest/cache/betha/:
    AAAA/empenhos.json, AAAA/contratos.json, diarias.json, folha/AAAA-MM.json, meta.json
"""
import argparse, csv, io, json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

SAIDA = Path('ingest/cache/betha')
ENTIDADE = {'MUNICIPIO': 'P', 'FUNDO MUNICIPAL DE SAUDE': 'S', 'CAMARA MUNICIPAL': 'C'}


def entidade(nome):
    n = (nome or '').upper()
    for k, v in ENTIDADE.items():
        if n.startswith(k):
            return v
    return 'P'


def num(v):
    try:
        return round(float(v or 0), 2)
    except (TypeError, ValueError):
        return 0.0


def texto(v, limite=None):
    s = re.sub(r'\s+', ' ', str(v or '')).strip()
    return s[:limite] if limite else s


def gravar(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return caminho.stat().st_size


def empenhos(arq):
    lista = json.loads(Path(arq).read_text(encoding='utf-8'))
    out = []
    for r in lista:
        lic = r.get('licitacao') or {}
        ct = r.get('contrato') or {}
        cred = r.get('credor') or {}
        pag = sorted(p.get('dataPagamento') for p in (r.get('pagamentos') or []) if p.get('dataPagamento'))
        liq = sorted(l.get('data') for l in (r.get('liquidacoes') or []) if l.get('data'))
        itens = [[texto(i.get('descricaoItem'), 300), i.get('quantidadeItem'), texto(i.get('unidadeMedidaItem')) or None,
                  i.get('valorUnitarioItem'), i.get('valorTotalItem')] for i in (r.get('itens') or [])[:80]]
        out.append({
            'e': entidade(r.get('nomeEntidade')),
            'n': r.get('numeroEmpenho'),
            'd': r.get('dataEmpenho'),
            'cr': texto(cred.get('nomeCredor')),
            'doc': texto(cred.get('cnpjCpfCredor')) or None,
            'cat': r.get('categoriaEmpenho'),
            'tp': r.get('tipoEmpenho'),
            'h': texto(r.get('historicoEmpenho'), 900),
            'org': texto(r.get('descricaoOrgao')),
            'el': r.get('mascaraElemento'),
            'eld': texto(r.get('descricaoElemento')),
            'det': texto(r.get('descricaoDetalhamentoElemento')),
            'grp': texto(r.get('grupoElemento')),
            'pa': texto(r.get('descricaoProjetoAtividade')),
            'rec': texto(r.get('descricaoRecurso')),
            'lic': [texto(lic.get('tipoLicitacao')), texto(lic.get('numeroLicitacao')), lic.get('dataLicitacao')] if lic.get('tipoLicitacao') else None,
            'ct': [texto(ct.get('numero')), ct.get('data')] if ct.get('numero') else None,
            'v': [num(r.get('valorEmpenhado', r.get('valorEmpenho'))), num(r.get('ValorAnuladoEmpenho')),
                  num(r.get('valorLiquidadoEmpenho')), num(r.get('valorPagoEmpenho'))],
            'dl': liq[0] if liq else None,
            'dp': pag[-1] if pag else None,
            'it': itens,
        })
    return out


def contratos(arq):
    out = []
    for r in json.loads(Path(arq).read_text(encoding='utf-8')):
        out.append({
            'e': entidade(r.get('nomeEntidade')),
            'n': texto(r.get('numero')), 'a': r.get('ano'),
            'instr': texto(r.get('instrumento')),
            'cr': texto(r.get('nomeContratado')), 'doc': texto(r.get('cnpjCpfContratado')) or None,
            'obj': texto(r.get('objeto'), 900),
            'vi': num(r.get('valorInicial')), 'vf': num(r.get('valorFinal')), 'va': num(r.get('valorAlterado')),
            'ass': r.get('dataAssinatura'), 'ini': r.get('dataVigenciaInicial'), 'fim': r.get('dataVigenciaFinal'),
            'prazo': texto(r.get('prazoAlterado')),
            'mod': texto(r.get('modalidadeLicitacao')) or None, 'lic': texto(r.get('numeroLicitacao')) or None,
            'alic': r.get('anoLicitacao'), 'fund': texto(r.get('fundamentoLegal')) or None,
            'emp': [[x.get('ano'), texto(x.get('numero'))] for x in (r.get('empenhos') or [])],
            'sit': texto(r.get('situacao')),
        })
    return out


def diarias(arq):
    out = []
    for r in json.loads(Path(arq).read_text(encoding='utf-8')):
        for x in (r.get('diarias') or [{}]):
            out.append({
                'e': entidade(r.get('nomeEntidade')),
                'n': r.get('numeroEmpenho'), 'd': r.get('dataEmpenho'),
                'cargo': texto(r.get('cargoCredor')) or None,
                'org': texto(r.get('descricaoOrgao')),
                'ini': x.get('dataInicial') or r.get('dataEmpenho'), 'fim': x.get('dataFinal'),
                'dest': texto(x.get('localDestino')), 'mot': texto(x.get('finalidade') or r.get('descricaoViagem'), 600),
                'q': x.get('quantidade'), 'vu': x.get('valorUnitario'), 'vt': num(x.get('valorTotal') or r.get('valorPagamento')),
            })
    return out


def reais(v):
    v = (v or '').replace('R$', '').strip()
    if not v or v == '-':
        return None
    return round(float(v.replace('.', '').replace(',', '.')), 2)


def folha(arq):
    linhas = list(csv.DictReader(io.StringIO(Path(arq).read_text(encoding='utf-8-sig')), delimiter=';'))
    out = []
    for r in linhas:
        g = lambda k: (r.get(k) or '').strip()
        out.append({
            'e': entidade(g('Entidade')), 'nome': g('Nome do servidor'), 'cargo': g('Cargo'), 'mat': g('Matrícula'),
            'tipo': g('Tipo de matricula'), 'vinc': g('Vínculo empregatício'), 'org': g('Órgão'), 'lot': g('Lotação'),
            'organ': g('Organograma'), 'nivel': g('Nível salarial'), 'adm': g('Data de admissão'), 'sit': g('Situação'),
            'contratual': reais(g('Remuneração contratual R$')), 'bruto': reais(g('Remuneração bruta R$')),
            'liquido': reais(g('Remuneração líquida R$')), 'prev': reais(g('Contribuição empregado(RGPS) R$')),
            'efcc': g('Efetivo em cargo comissionado'), 'resc': g('Data da rescisão'),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bruto', required=True)
    ap.add_argument('--atualizado', help='data da última atualização mostrada pelo portal (AAAA-MM-DD)')
    a = ap.parse_args()
    bruto = Path(a.bruto)
    meta = {'coletadoEm': datetime.now(ZoneInfo('America/Sao_Paulo')).isoformat(timespec='seconds'), 'arquivos': {}}
    for f in sorted(bruto.iterdir()):
        m = re.match(r'execucao-(\d{4})\.json$', f.name)
        if m:
            dados = empenhos(f)
            meta['arquivos'][f'{m[1]}/empenhos.json'] = {'registros': len(dados), 'bytes': gravar(SAIDA / m[1] / 'empenhos.json', dados)}
            meta.setdefault('ate', {})[m[1]] = max((x['d'] for x in dados if x['d']), default=None)
            continue
        m = re.match(r'contratos-(\d{4})\.json$', f.name)
        if m:
            dados = contratos(f)
            meta['arquivos'][f'{m[1]}/contratos.json'] = {'registros': len(dados), 'bytes': gravar(SAIDA / m[1] / 'contratos.json', dados)}
            continue
        if f.name == 'diarias.json':
            dados = diarias(f)
            meta['arquivos']['diarias.json'] = {'registros': len(dados), 'bytes': gravar(SAIDA / 'diarias.json', dados)}
            continue
        m = re.match(r'cordilheira-folha-(\d{4})-(\d{2})\.csv$', f.name)
        if m:
            dados = folha(f)
            meta['arquivos'][f'folha/{m[1]}-{m[2]}.json'] = {'registros': len(dados), 'bytes': gravar(SAIDA / 'folha' / f'{m[1]}-{m[2]}.json', dados)}
    if a.atualizado:
        meta['atualizadoPortal'] = a.atualizado
    antigo = SAIDA / 'meta.json'
    if antigo.exists():
        velho = json.loads(antigo.read_text(encoding='utf-8'))
        velho['arquivos'].update(meta['arquivos'])
        velho.setdefault('ate', {}).update(meta.get('ate', {}))
        velho.update({k: v for k, v in meta.items() if k not in ('arquivos', 'ate')})
        meta = velho
    gravar(antigo, meta)
    for k, v in sorted(meta['arquivos'].items()):
        print(f'{k}: {v["registros"]} registros, {v["bytes"] / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
