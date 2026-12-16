// Portal da Transparência de Cordilheira Alta (Betha Cloud) → modelo normalizado (Bundle).
//
// Lê o que scripts/betha_compactar.py gravou em ingest/cache/betha/:
//   <ano>/empenhos.json   Execução Detalhada de Despesas: cada empenho com credor, órgão, elemento, licitação,
//                         itens comprados, valores (empenhado, anulado, liquidado, pago) e datas de pagamento
//   <ano>/contratos.json  contratos com valor inicial, valor alterado por aditivos e empenhos ligados
//   diarias.json          diárias de viagem (cargo, destino, motivo, valores)
//
// Três entidades publicam no mesmo portal: Prefeitura (P), Fundo Municipal de Saúde (S) e Câmara (C).
// A numeração dos empenhos é de cada entidade, por isso a chave leva a letra (2026-s115 = empenho 115 do Fundo).
// O portal mascara o CNPJ ("12.345.678/****-**"): a empresa é identificada pela raiz (8 primeiros dígitos).

import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Categoria, Qualidade, TipoCredor } from '../../lib/types';
import { ENTIDADES, idGasto } from '../../lib/compacto';
import type { Bundle, CnpjInfo, Contrato, Diaria, Empenho, Fornecedor, Item, Licitacao } from '../types';
import { categorizar, itemComparavel } from '../categorize';
import { centavos, hashCurto, limparDescricao, nomeEmpresa, ocultarPacientes, onlyDigits, semAcento } from '../normalize';
import { detectarAlertas } from '../rules';

export const DIR_BETHA = 'ingest/cache/betha';

type Ent = 'P' | 'S' | 'C';
interface EmpArq {
  e: Ent; n: number; d: string | null; cr: string; doc: string | null; cat: string; tp: string; h: string; org: string;
  el: string | null; eld: string; det: string; grp: string; pa: string; rec: string;
  lic: [string, string, string | null] | null; ct: [string, string | null] | null;
  v: [number, number, number, number]; dl: string | null; dp: string | null;
  it: [string, number | null, string | null, number | null, number | null][];
}
interface ContratoArq {
  e: Ent; n: string; a: number; instr: string; cr: string; doc: string | null; obj: string; vi: number; vf: number; va: number;
  ass: string | null; ini: string | null; fim: string | null; prazo: string; mod: string | null; lic: string | null; alic: number | null;
  fund: string | null; emp: [number, string][]; sit: string;
}
interface DiariaArq { e: Ent; n: number; d: string; cargo: string | null; org: string; ini: string; fim: string | null; dest: string; mot: string; q: number | null; vu: number | null; vt: number }
export interface MetaBetha { coletadoEm: string; atualizadoPortal?: string; ate?: Record<string, string | null> }

const ler = <T,>(arq: string): T | null => (existsSync(arq) ? (JSON.parse(readFileSync(arq, 'utf8')) as T) : null);
export const lerMeta = (dir = DIR_BETHA) => ler<MetaBetha>(join(dir, 'meta.json'));
export const lerEmpenhosArq = (ano: number, dir = DIR_BETHA) => ler<EmpArq[]>(join(dir, String(ano), 'empenhos.json')) ?? [];

const NUM_ENT: Record<Ent, number> = { P: 1, S: 2, C: 3 };
const NOME_ENT: Record<Ent, string | null> = { P: null, S: ENTIDADES.s, C: ENTIDADES.c };

// ---------------------------------------------------------------- credor
/** "58.898.106/****-**" → "R58898106" (raiz do CNPJ); CPF mascarado → null. */
export function raizCnpj(doc: string | null | undefined): string | null {
  const m = /^(\d{2})\.?(\d{3})\.?(\d{3})\//.exec((doc ?? '').trim());
  return m ? `R${m[1]}${m[2]}${m[3]}` : null;
}
const ehCpf = (doc: string | null | undefined) => /^\d{3}\.\d{3}\.\*{3}-\*{2}$/.test((doc ?? '').trim());

/** CNPJ completo da matriz (ordem 0001) a partir da raiz, com os dígitos verificadores calculados. */
export function cnpjMatriz(raiz: string): string {
  const base = `${raiz.replace(/\D/g, '')}0001`.split('').map(Number);
  const dv = (nums: number[]) => {
    const pesos = nums.length === 12 ? [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] : [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    const r = nums.reduce((s, n, i) => s + n * pesos[i], 0) % 11;
    return r < 2 ? 0 : 11 - r;
  };
  const d1 = dv(base);
  const d2 = dv([...base, d1]);
  return [...base, d1, d2].join('');
}

const ORGAO = /\b(MUNICIPIO|PREFEITURA|CAMARA (MUNICIPAL|DE VEREADORES)|FUNDO (MUNICIPAL|NACIONAL|ESTADUAL)|INSS|INSTITUTO NACIONAL DO SEGURO|PASEP|RECEITA FEDERAL|PODER JUDICIARIO|JUSTICA|TRIBUNAL|MINISTERIO PUBLICO|ESTADO DE|GOVERNO|SECRETARIA (DA|DE|DO) |CAIXA ECONOMICA|BANCO DO BRASIL|BADESC|BNDES|CONSORCIO|CINCATARINA|CIS-AMOSC|AMOSC|FECAM|ASSOCIACAO DOS MUNICIPIOS|UNIAO FEDERAL|DETRAN|CASAN|CELESC|CORREIOS|EMPRESA BRASILEIRA DE CORREIOS|CARTORIO|TABELIONATO|REGISTRO DE IMOVEIS|CIDASC|EPAGRI)\b/;

export function tipoDoCredor(nome: string, doc: string | null): TipoCredor {
  const n = semAcento((nome ?? '').toUpperCase());
  if (ORGAO.test(n)) return 'ORGAO';
  if (raizCnpj(doc)) return 'PJ';
  return 'PF';
}

// ---------------------------------------------------------------- textos
/** O histórico costuma repetir o objeto da licitação e depois dizer o que foi comprado: fica a parte específica. */
export function descricaoDoHistorico(h: string, credor: string, pf: boolean) {
  let s = h ?? '';
  const m = /DESPESAS?\s+EM\w{0,3}PENHADAS?\s+(REFERENTES?|REF\.?|PARA|COM)\s+(A|AO|AOS|À|ÀS|AS)?\s*/i.exec(s);
  if (m && s.length - (m.index + m[0].length) > 15) s = s.slice(m.index + m[0].length);
  if (pf && credor) {
    const nome = credor.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+');
    s = s.replace(new RegExp(nome, 'gi'), '(nome omitido)');
  }
  s = ocultarPacientes(s);
  return limparDescricao(s.length > 400 ? `${s.slice(0, 400).replace(/\s+\S*$/, '')}…` : s);
}

/** "Pregão Eletrônico", "Prego Eletrnico" (texto com acento perdido), "CONCORRENCIA_ELETRONICA" → nome padrão. */
export function modalidadeBetha(t: string | null | undefined): string | null {
  const s = semAcento((t ?? '').toUpperCase()).replace(/_/g, ' ').replace(/[^A-Z ]/g, '');
  if (!s || s === 'OUTROS') return null;
  if (/^PREG.*ELETR/.test(s)) return 'Pregão Eletrônico';
  if (/^PREG/.test(s)) return 'Pregão Presencial';
  if (/^DISPENSA.*ELETR/.test(s)) return 'Dispensa Eletrônica';
  if (/^DISPENSA/.test(s)) return 'Dispensa de Licitação';
  if (/^INEXIG/.test(s)) return 'Inexigibilidade de Licitação';
  if (/^CONCORR.*ELETR/.test(s)) return 'Concorrência Eletrônica';
  if (/^CONCORR/.test(s)) return 'Concorrência';
  if (/^TOMADA/.test(s)) return 'Tomada de Preços';
  if (/^CREDENC/.test(s)) return 'Credenciamento';
  if (/^CHAMADA/.test(s)) return 'Chamada Pública';
  if (/^CONVITE/.test(s)) return 'Convite';
  if (/^LEIL/.test(s)) return 'Leilão';
  return nomeEmpresa(t);
}
const SEM_LICITACAO = /dispensa|inexig|credenciamento|chamada p/i;
const slug = (s: string) => semAcento(s.toLowerCase()).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const chaveLicitacao = (ent: Ent, modalidade: string, numero: string, ano: number) => `${ent}-${ano}-${slug(modalidade)}-${numero.replace(/\D/g, '') || numero}`;

/** "Curitiba não usar" → "Curitiba" */
export function formatarDestino(d: string) {
  const s = (d ?? '').replace(/\bn[aã]o usar\b/gi, '').replace(/\s+/g, ' ').trim();
  const m = s.match(/^(.*?)\s*[-/]\s*([A-Za-z]{2})$/);
  return m ? `${nomeEmpresa(m[1])}/${m[2].toUpperCase()}` : nomeEmpresa(s) || 'Não informado';
}

const ABREV: [RegExp, string][] = [[/\bSecret\.\s*/g, 'Secretaria de '], [/\bBás\./g, 'Básico'], [/\bLimp\./g, 'Limpeza'], [/\bAdm\./g, 'Administração'],
  [/\bDesenv\./g, 'Desenvolvimento'], [/\bAssist\./g, 'Assistência'], [/\bMun\./g, 'Municipal'], [/\bde\s+de\b/g, 'de']];
function nomeOrgao(org: string, ent: Ent) {
  let s = (org ?? '').replace(/\s+/g, ' ').trim();
  for (const [re, v] of ABREV) s = s.replace(re, v);
  s = s.replace(/\s+/g, ' ').trim();
  if (!s) return ent === 'C' ? 'Câmara de Vereadores' : ent === 'S' ? 'Fundo Municipal de Saúde' : null;
  return nomeEmpresa(s);
}

// ---------------------------------------------------------------- montagem
export interface EntradaBetha {
  ano: number;
  dir?: string;
  cnpjs: Map<string, CnpjInfo | null>;
  fontesDescritas: string[];
}

/** Raízes de CNPJ dos credores e contratados do ano (para consultar o cadastro da matriz). */
export function raizesDoAno(ano: number, dir = DIR_BETHA): string[] {
  const r = new Set<string>();
  for (const x of lerEmpenhosArq(ano, dir)) { const k = raizCnpj(x.doc); if (k) r.add(k); }
  for (const c of ler<ContratoArq[]>(join(dir, String(ano), 'contratos.json')) ?? []) { const k = raizCnpj(c.doc); if (k) r.add(k); }
  return [...r];
}

const curto = (t: string, n: number) => (t.length > n ? `${t.slice(0, n).replace(/\s+\S*$/, '')}…` : t);
const valorLiquido = (x: EmpArq) => centavos(x.v[0] - x.v[1]);

/** Totais mensais (pela data do empenho) de um ano — para a comparação com o ano anterior. */
export function mensalDoAno(ano: number, dir = DIR_BETHA) {
  const porMes = Array.from({ length: 12 }, (_, i) => ({ mes: i + 1, valor: 0 }));
  let total = 0;
  for (const x of lerEmpenhosArq(ano, dir)) {
    const v = valorLiquido(x);
    if (v <= 0 || !x.d || x.d.slice(0, 4) !== String(ano)) continue;
    porMes[Number(x.d.slice(5, 7)) - 1].valor += v;
    total += v;
  }
  return { mensal: porMes.map((m) => ({ ...m, valor: centavos(m.valor) })), total: centavos(total) };
}

/** Confere se a razão social da matriz bate com o nome publicado (evita ligar a empresa errada). */
function mesmoNome(a: string, b: string) {
  const t = (s: string) => new Set(semAcento(s.toUpperCase()).replace(/[^A-Z0-9 ]/g, ' ').split(/\s+/).filter((w) => w.length > 2 && !/^(LTDA|EIRELI|EPP|COMERCIO|SERVICOS|DE|DA|DO)$/.test(w)));
  const x = t(a), y = t(b);
  if (!x.size || !y.size) return false;
  let comuns = 0;
  for (const w of x) if (y.has(w)) comuns++;
  return comuns / Math.min(x.size, y.size) >= 0.5;
}

export function montarBundleBetha(e: EntradaBetha): Bundle {
  const dir = e.dir ?? DIR_BETHA;
  const arq = lerEmpenhosArq(e.ano, dir);
  if (!arq.length) throw new Error(`sem empenhos em ${dir}/${e.ano}/empenhos.json (rode scripts/betha_compactar.py)`);
  const contratosArq = ler<ContratoArq[]>(join(dir, String(e.ano), 'contratos.json')) ?? [];
  const diariasArq = ler<DiariaArq[]>(join(dir, 'diarias.json')) ?? [];

  const fornecedores = new Map<string, Fornecedor>();
  const licitacoes = new Map<string, Licitacao>();
  const empenhos: Empenho[] = [];
  const vistos = new Map<string, Empenho>();

  const fornecedor = (nomeBruto: string, doc: string | null, tipo: TipoCredor): string => {
    const raiz = raizCnpj(doc);
    const id = tipo === 'FOLHA' ? 'FOLHA' : raiz ?? (tipo === 'PF' ? `F${hashCurto(`${nomeBruto}|${doc ?? ''}`)}` : `N${hashCurto(semAcento(nomeBruto.toUpperCase()))}`);
    if (!fornecedores.has(id)) {
      const cheio = raiz ? cnpjMatriz(raiz) : null;
      const info0 = cheio ? e.cnpjs.get(cheio) : null;
      const info = info0 && mesmoNome(info0.razao_social, nomeBruto) ? info0 : null;
      fornecedores.set(id, {
        cpfCnpj: id,
        tipo,
        nome: tipo === 'FOLHA' ? 'Servidores municipais (folha e encargos)' : tipo === 'PF' ? 'Pessoa física' : nomeEmpresa(nomeBruto),
        nomeFantasia: info?.nome_fantasia ? nomeEmpresa(info.nome_fantasia) : null,
        dataAbertura: info?.data_inicio_atividade ?? null,
        cnae: info?.cnae_fiscal_descricao ?? null,
        municipio: info?.municipio ? nomeEmpresa(info.municipio) : null,
        uf: info?.uf ?? null,
        situacao: info?.descricao_situacao_cadastral ?? null,
      });
    }
    return id;
  };

  for (const x of arq) {
    if (!x.d || x.d.slice(0, 4) !== String(e.ano)) continue;
    const valor = valorLiquido(x);
    const key = idGasto(e.ano, x.n, NOME_ENT[x.e]);
    const ja = vistos.get(key);
    if (ja) { // o mesmo empenho repetido no arquivo: soma
      ja.valorEmpenhado = centavos(ja.valorEmpenhado + valor);
      ja.valorLiquidado = centavos(ja.valorLiquidado + x.v[2]);
      ja.valorPago = centavos(ja.valorPago + x.v[3]);
      continue;
    }
    if (valor <= 0) continue; // empenho anulado por inteiro (ex.: desdobrado em outros)
    const folha = x.cat === 'FOLHA' || /^31/.test(x.el ?? '');
    const tipo: TipoCredor = folha ? 'FOLHA' : tipoDoCredor(x.cr, x.doc);
    const id = fornecedor(x.cr, x.doc, tipo);
    const modalidade = x.lic ? modalidadeBetha(x.lic[0]) : null;
    let lic: Licitacao | undefined;
    if (modalidade && x.lic) {
      const anoLic = Number((x.lic[2] ?? '').slice(0, 4)) || e.ano;
      const k = chaveLicitacao(x.e, modalidade, x.lic[1], anoLic);
      lic = licitacoes.get(k);
      if (!lic) {
        lic = {
          key: k, entidade: NUM_ENT[x.e], ano: anoLic, numero: Number(x.lic[1].replace(/\D/g, '')) || 0, modalidade,
          numeroModalidade: Number(x.lic[1].replace(/\D/g, '')) || null, situacao: null, abertura: x.lic[2], homologacao: x.lic[2],
          prazoInicial: null, prazoFinal: null, valorEstimado: null, valorHomologado: null, objetivo: null, objetivoLimpo: null,
          semLicitacao: SEM_LICITACAO.test(modalidade), itens: [], raw: { betha: x.lic },
        };
        licitacoes.set(k, lic);
      }
    }
    const pf = tipo === 'PF';
    const descricaoOriginal = x.h || [x.eld, x.pa].filter(Boolean).join(' / ');
    const descricao = folha
      ? limparDescricao(x.det && !/pessoal|vencimentos/i.test(x.eld) ? `${x.eld} (${x.det})` : x.eld || 'Folha de pagamento')
      : x.h ? descricaoDoHistorico(x.h, x.cr, pf) : limparDescricao([x.eld, x.pa].filter(Boolean).join(' – '));
    const secretaria = nomeOrgao(x.org, x.e);
    const categoria: Categoria = folha ? 'folha' : x.cat === 'DIARIA' ? 'diarias' : categorizar(`${descricao} ${x.eld} ${x.pa}`, x.el, secretaria);
    const itens: Item[] = x.it.map(([desc, q, u, vu, vt], i) => ({
      codigo: i + 1, descricao: curto(limparDescricao(ocultarPacientes(desc)), 160), descricaoCompleta: null, itemNormalizado: itemComparavel(desc, u),
      quantidade: q, unidade: u, valorUnitario: vu, valorTotal: vt,
    }));
    const aplica = tipo === 'PJ' || tipo === 'PF';
    const emp: Empenho = {
      key,
      entidade: NUM_ENT[x.e],
      ano: e.ano,
      numero: x.n,
      dataEmpenho: x.d,
      dataAproximada: false,
      dataLicitacao: lic?.homologacao ?? null,
      cpfCnpj: id,
      tipoCredor: tipo,
      credorNome: fornecedores.get(id)!.nome,
      descricaoOriginal,
      descricao,
      fonteRecurso: x.rec || null,
      secretaria,
      elemento: x.el,
      categoria,
      modalidade,
      numeroLicitacao: lic?.numero ?? null,
      licitacaoKey: lic?.key ?? null,
      semLicitacao: aplica && categoria !== 'diarias' && !!lic?.semLicitacao,
      valorEmpenhado: valor,
      valorLiquidado: Math.min(x.v[2], valor),
      valorPago: Math.min(x.v[3], valor),
      dataUltimoPagamento: x.dp,
      origem: ['betha'],
      raw: {},
      itens: itens.length ? itens : undefined,
      entidadeNome: NOME_ENT[x.e],
    };
    vistos.set(key, emp);
    empenhos.push(emp);
  }

  // ---- contratos (o portal já traz o valor somado dos aditivos: valor alterado)
  const contratos: Contrato[] = [];
  for (const c of contratosArq) {
    if (!/contrato/i.test(c.instr) || !c.vi) continue;
    const tipo = tipoDoCredor(c.cr, c.doc);
    if (tipo !== 'PJ') continue;
    const id = fornecedor(c.cr, c.doc, tipo);
    const mod = modalidadeBetha(c.mod);
    const licKey = mod && c.lic ? chaveLicitacao(c.e, mod, c.lic, c.alic ?? c.a) : null;
    contratos.push({
      key: `${c.a}-${c.e === 'P' ? '' : c.e.toLowerCase()}${c.n}`,
      ano: c.a,
      numero: `${c.n}/${c.a}`,
      cpfCnpj: id,
      objeto: limparDescricao(c.obj),
      valorInicial: c.vi,
      dataAssinatura: c.ass,
      licitacaoKey: licKey && licitacoes.has(licKey) ? licKey : null,
      aditivos: c.va > 0 ? [{ numero: 1, data: c.fim ?? c.ass ?? '', tipo: c.prazo && !/^0\b/.test(c.prazo) ? 'valor_prazo' : 'valor', valor: c.va, justificativa: `valor alterado por aditivo(s)${c.prazo && c.prazo !== '0 dias' ? `; prazo alterado em ${c.prazo}` : ''}` }] : [],
    });
  }

  // ---- diárias
  const diarias: Diaria[] = diariasArq.filter((d) => (d.ini ?? d.d)?.startsWith(String(e.ano))).map((d) => ({
    dataSaida: d.ini ?? d.d,
    dataRetorno: d.fim,
    servidor: null,
    cargo: d.cargo ? nomeEmpresa(d.cargo.replace(/\s*-\s*ACT$/i, ' (temporário)')) : d.e === 'C' ? 'Câmara de Vereadores' : 'Não informado',
    secretaria: nomeOrgao(d.org, d.e) ?? 'Não informada',
    destino: formatarDestino(d.dest),
    motivo: descricaoDoHistorico(d.mot, '', false),
    quantidade: d.q ?? 1,
    valorUnitario: d.vu ?? (d.q ? centavos(d.vt / d.q) : null),
    valorTotal: d.vt,
    numeroEmpenho: d.n,
    ano: e.ano,
    chave: hashCurto(`${d.e}|${d.n}|${d.ini}|${d.dest}|${d.vt}`),
  }));

  const anterior = mensalDoAno(e.ano - 1, dir);
  const qualidade: Qualidade = {
    datas: 'exatas',
    erroMedianoDias: 0,
    erroP90Dias: 0,
    pagamentos: true,
    secretarias: true,
    modalidades: 'parciais',
    fontes: e.fontesDescritas,
  };
  const listaFornecedores = [...fornecedores.values()];
  const listaLicitacoes = [...licitacoes.values()];
  const alertas = detectarAlertas({ ano: e.ano, empenhos, fornecedores: listaFornecedores, licitacoes: listaLicitacoes, contratos });
  return {
    ano: e.ano,
    empenhos,
    fornecedores: listaFornecedores,
    licitacoes: listaLicitacoes,
    contratos,
    diarias,
    alertas,
    historicoAnterior: anterior.mensal,
    anteriorTotal: anterior.total,
    qualidade,
  };
}
