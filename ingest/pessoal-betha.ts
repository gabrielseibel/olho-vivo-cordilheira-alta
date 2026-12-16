// Folha publicada no Portal da Transparência de Cordilheira Alta (Betha, consulta "Servidores e Remunerações"):
// um arquivo por competência em ingest/cache/betha/folha/AAAA-MM.json (scripts/betha_compactar.py).
// A mesma consulta traz a Prefeitura e a Câmara; o portal publica o bruto e o líquido de cada pessoa,
// então os descontos (previdência, imposto de renda e descontos pessoais) são a diferença entre os dois.

import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type * as F from '../lib/types';
import { paraPessoal, type FolhaBruta } from './pessoal';
import { DIR_BETHA } from './sources/betha';
import { LINKS } from './config';

interface Linha {
  e: 'P' | 'S' | 'C'; nome: string; cargo: string; mat: string; tipo: string; vinc: string; org: string; lot: string; organ: string;
  nivel: string; adm: string; sit: string; contratual: number | null; bruto: number | null; liquido: number | null; prev: number | null;
  efcc: string; resc: string;
}

/** Regime como o site entende (pessoal.ts/vinculoDo): efetivo, temporário, comissão, político, aposentado. */
export function regimeDe(l: Pick<Linha, 'tipo' | 'vinc' | 'cargo' | 'efcc'>): string {
  const tipo = (l.tipo ?? '').toLowerCase();
  if (tipo.startsWith('aposent')) return 'Aposentado';
  if (tipo.startsWith('pension')) return 'Pensionista';
  const v = (l.vinc ?? '').toUpperCase();
  const cargo = (l.cargo ?? '').toUpperCase();
  if (/POL[IÍ]TIC|ELETIV/.test(v) || /^(PREFEITO|VICE[- ]PREFEITO|VEREADOR)\b/.test(cargo)) return 'Agente político';
  if (/CONSELHEIR/.test(v)) return 'Conselheiro tutelar';
  // na Betha, "CONTRATADO - ESTATUTÁRIO" é a admissão em caráter temporário (ACT)
  if (/CONTRATAD|TEMPOR/.test(v) || /\bACT\b/.test(cargo)) return 'Temporário (ACT)';
  if (/COMISS/.test(v)) return 'Cargo em comissão';
  if (/EFETIVO|ESTATUT|CONCURS/.test(v)) return 'Efetivo';
  return v ? v.charAt(0) + v.slice(1).toLowerCase() : 'Não informado';
}

const SETOR: Record<string, string> = { Administracao: 'Administração', 'Obras Serviços Urbanos': 'Obras e Serviços Urbanos' };

const vazio = (): FolhaBruta['fora'] => ({ aposentadosPensionistas: { n: 0, total: 0 }, estagiariosAprendizes: { n: 0, total: 0 } });

export function paraFolhaBruta(linhas: Linha[], referencia: string): FolhaBruta {
  const fora = vazio();
  const pessoas: FolhaBruta['pessoas'] = [];
  for (const l of linhas) {
    const bruto = l.bruto ?? 0;
    if (!bruto) continue;
    if (/^(estagi|aprendiz)/i.test(l.tipo)) {
      fora.estagiariosAprendizes.n++;
      fora.estagiariosAprendizes.total = Math.round((fora.estagiariosAprendizes.total + bruto) * 100) / 100;
      continue;
    }
    const regime = regimeDe(l);
    const camara = l.e === 'C';
    const org = (l.org ?? '').trim();
    const setor = camara ? 'Câmara de Vereadores' : SETOR[org] ?? (org || 'Não informado');
    const sub = camara
      ? (/vereador/i.test(l.organ) ? 'Vereadores' : 'Servidores da Câmara')
      : (l.organ || l.lot || '').replace(/\s+/g, ' ').trim();
    const cargo = l.cargo.replace(/\s*-\s*ACT$/i, '').trim();
    pessoas.push({
      nome: l.nome,
      funcao: cargo || 'Não informado',
      lotacao: sub && sub !== '-' && sub.toLowerCase() !== setor.toLowerCase() ? `${setor}/${sub}` : setor,
      regime,
      admissao: l.adm && l.adm !== '-' ? l.adm : '',
      rescisao: l.resc && l.resc !== '-' ? l.resc : '',
      bruto,
      partes: {},
      fg: /^sim/i.test(l.efcc) ? ['Efetivo em cargo de comissão'] : [],
      descontos: l.liquido != null ? Math.max(0, Math.round((bruto - l.liquido) * 100) / 100) : null,
    });
  }
  return { referencia, pessoas, fora };
}

const arquivo = (ano: number, mes: number, dir: string) => join(dir, 'folha', `${ano}-${String(mes).padStart(2, '0')}.json`);

function lerMes(ano: number, mes: number, dir: string): Linha[] | null {
  const a = arquivo(ano, mes, dir);
  if (!existsSync(a)) return null;
  try {
    return JSON.parse(readFileSync(a, 'utf8')) as Linha[];
  } catch (e) {
    console.warn(`    folha ${ano}-${mes} ilegível:`, (e as Error).message);
    return null;
  }
}

/** Meses do ano com folha publicada. */
export function mesesComFolha(ano: number, dir = DIR_BETHA): number[] {
  const pasta = join(dir, 'folha');
  if (!existsSync(pasta)) return [];
  return readdirSync(pasta)
    .map((n) => new RegExp(`^${ano}-(\\d{2})\\.json$`).exec(n)?.[1])
    .filter((m): m is string => !!m)
    .map(Number)
    .filter((m) => (lerMes(ano, m, dir) ?? []).length > 0)
    .sort((a, b) => a - b);
}

function montar(linhas: Linha[], ano: number, mes: number, coletadoEm: string): F.Pessoal | null {
  if (!linhas.length) return null;
  const ref = `${ano}-${String(mes).padStart(2, '0')}`;
  const pref = paraFolhaBruta(linhas.filter((l) => l.e !== 'C'), ref);
  const camara = paraFolhaBruta(linhas.filter((l) => l.e === 'C'), ref);
  // aposentados e pensionistas ficam na lista, com o filtro "Aposentados"; o total fora da lista fica zerado
  return paraPessoal({
    ...pref,
    coletadoEm,
    fonte: LINKS.servidores ?? LINKS.portal,
    nota: 'O portal publica o salário bruto e o líquido de cada pessoa; os descontos são a diferença entre os dois.',
    camara: camara.pessoas.length ? camara : null,
  });
}

/**
 * Folha de um mês (com `mes`) ou a que aparece no ano todo: a mais recente do ano corrente; num ano já
 * encerrado, a de novembro (dezembro traz o 13º e não se compara com os outros meses).
 */
export function lerPessoalBetha(ano: number, mes?: number, dir = DIR_BETHA, hoje = new Date().toISOString().slice(0, 10), coletadoEm = new Date().toISOString()): F.Pessoal | null {
  if (mes) return montar(lerMes(ano, mes, dir) ?? [], ano, mes, coletadoEm);
  const meses = mesesComFolha(ano, dir);
  const fechado = ano < Number(hoje.slice(0, 4));
  const m = fechado && meses.includes(11) ? 11 : meses.at(-1);
  return m ? montar(lerMes(ano, m, dir) ?? [], ano, m, coletadoEm) : null;
}
