import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cnpjMatriz, descricaoDoHistorico, formatarDestino, modalidadeBetha, raizCnpj, tipoDoCredor } from '../ingest/sources/betha';
import { regimeDe } from '../ingest/pessoal-betha';
import { vinculoDo } from '../ingest/pessoal';
import { formatarDocumento } from '../ingest/normalize';
import { compactar, descompactar, idGasto } from '../lib/compacto';
import type { Gasto } from '../lib/types';

test('CNPJ mascarado vira raiz e a matriz é calculada com os dígitos verificadores', () => {
  assert.equal(raizCnpj('00.000.000/****-**'), 'R00000000');
  assert.equal(raizCnpj('708.433.***-**'), null);
  assert.equal(cnpjMatriz('R00000000'), '00000000000191'); // Banco do Brasil
  assert.equal(formatarDocumento('R58898106', 'PJ'), '58.898.106/****-**');
  assert.equal(tipoDoCredor('DISTRIBUIDORA ZANOMA LTDA', '58.898.106/****-**'), 'PJ');
  assert.equal(tipoDoCredor('FUNDO MUNICIPAL DE SAUDE DE CORDILHEIRA ALTA', '11.111.111/****-**'), 'ORGAO');
  assert.equal(tipoDoCredor('FULANO DE TAL', '708.433.***-**'), 'PF');
});

test('modalidades com acento perdido e nomes técnicos ficam no nome padrão', () => {
  assert.equal(modalidadeBetha('Prego Eletrnico'), 'Pregão Eletrônico');
  assert.equal(modalidadeBetha('CONCORRENCIA_ELETRONICA'), 'Concorrência Eletrônica');
  assert.equal(modalidadeBetha('Dispensa de Licitao'), 'Dispensa de Licitação');
  assert.equal(modalidadeBetha('OUTROS'), null);
});

test('histórico: fica a parte específica, sem o nome da pessoa física', () => {
  const d = descricaoDoHistorico('REGISTRO DE PREÇOS PARA MERENDA. DESPESA EMPENHADA REFERENTE A AQUISIÇÃO DE GÊNEROS ALIMENTÍCIOS PARA A ESCOLA', '', false);
  assert.match(d, /^Aquisição de gêneros alimentícios/);
  const p = descricaoDoHistorico('DIÁRIAS AO SERVIDOR JOAO DA SILVA PARA VIAGEM A CHAPECÓ', 'JOAO DA SILVA', true);
  assert.doesNotMatch(p, /silva/i);
  assert.equal(formatarDestino('Curitiba não usar'), 'Curitiba');
});

test('gastos de órgãos diferentes com o mesmo número têm ids diferentes', () => {
  assert.equal(idGasto(2026, 115, null), '2026-115');
  assert.equal(idGasto(2026, 115, 'Fundo Municipal de Saúde'), '2026-s115');
  assert.equal(idGasto(2026, 115, 'Câmara de Vereadores'), '2026-c115');
  const base = { ano: 2026, numero: 115, data: '2026-01-02', quemRecebeu: 'X', documento: null, fornecedorId: 1, tipoCredor: 'PJ', descricao: 'd',
    secretaria: 's', categoria: 'outros', modalidade: null, semLicitacao: false, licitacao: null, reservado: 1, entregue: 0, transferido: 0,
    status: 'reservado', fonteRecurso: '', alertas: [], compraId: null } as unknown as Gasto;
  const gs = [{ ...base, id: '2026-115' }, { ...base, id: '2026-s115', entidade: 'Fundo Municipal de Saúde' }];
  const ids = descompactar(compactar(2026, gs)).map((g) => g.id);
  assert.deepEqual(ids, ['2026-115', '2026-s115']);
});

test('regime da folha da Betha', () => {
  const r = (vinc: string, cargo = 'X', tipo = 'Funcionário') => vinculoDo(regimeDe({ vinc, cargo, tipo, efcc: 'Não' }));
  assert.equal(r('CONTRATADO - ESTATUTÁRIO', 'PROFESSOR - ACT'), 'contratado');
  assert.equal(r('SERVIDOR PÚBLICO EFETIVO'), 'concursado');
  assert.equal(r('COMISSIONADO'), 'cc');
  assert.equal(r('Agente Político', 'VEREADOR'), 'politico');
  assert.equal(r('', 'X', 'Aposentado'), 'aposentado');
});
