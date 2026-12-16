# Olho Vivo Cordilheira Alta

Os gastos e os salários da Prefeitura de Cordilheira Alta/SC (IBGE 4204350) em linguagem simples, no celular:
quanto foi gasto, com quem, o que foi comprado (itens e preços), salários de servidores e vereadores e avisos
automáticos com números oficiais para conferir. Mesmo projeto do Olho Vivo Nonoai e do Olho Vivo Gaurama,
com a leitura adaptada ao Portal da Transparência da Betha.

Site: https://gabrielseibel.github.io/olho-vivo-cordilheira-alta/ (em teste, feito com dados públicos; não é canal oficial da prefeitura).

## De onde vêm os dados

Portal da Transparência de Cordilheira Alta (Betha Cloud):
https://transparencia.betha.cloud/#/U_tsaS4lV_xRP5qIKLZR0w==

| No site | Consulta do portal | Como baixar |
|---|---|---|
| Gastos, empresas, itens comprados, avisos | Execução Detalhada de Despesas (31268) | Dados abertos → Baixar arquivo → JSON, um ano por vez |
| Aditivos de contrato | Contratos (31381) | Dados abertos → Baixar arquivo → JSON, um ano por vez |
| Diárias | Despesas de Diárias e Viagens (31348) | Dados abertos → Baixar arquivo → JSON, categoria "Diária" |
| Salários (Prefeitura e Câmara) | Servidores e Remunerações (406804) | Filtro de competência → Opções de formato → CSV, um mês por vez |

A mesma Execução de Despesas traz a Prefeitura, o Fundo Municipal de Saúde e a Câmara. Cada órgão numera os
próprios empenhos, então o endereço do gasto leva a letra do órgão: `2026-115` (Prefeitura), `2026-s115`
(Fundo de Saúde), `2026-c115` (Câmara).

O portal mascara o CNPJ (`12.345.678/****-**`). O site mostra como o portal publica e usa a raiz (8 primeiros
dígitos) para consultar o cadastro da matriz na Receita Federal (via BrasilAPI), só quando a razão social bate
com o nome publicado.

Salários: o portal publica o bruto e o líquido de cada pessoa; os descontos são a diferença (previdência, imposto
de renda e descontos pessoais). Estagiários aparecem só no total.

## Atualizar os dados

O portal recusa acesso vindo de servidores (o GitHub recebe "403 Forbidden"), então a coleta não roda no GitHub
Actions. Os arquivos são baixados num navegador comum, pela própria página do portal, e depois convertidos:

```bash
# nomes esperados na pasta: execucao-AAAA.json, contratos-AAAA.json, diarias.json, cordilheira-folha-AAAA-MM.csv
python3 scripts/betha_compactar.py --bruto ~/Downloads/cordilheira --atualizado AAAA-MM-DD
git add ingest/cache/betha && git commit -m "dados: AAAA-MM-DD" && git push
```

O push dispara `.github/workflows/pages.yml`, que monta `public/dados/<ano>/` (com a consulta de CNPJs),
roda os testes, faz o build e publica no GitHub Pages.

## Estrutura

```
olho-vivo-cordilheira-alta/
├── app/, components/, lib/   site (Next.js, exportação estática)
├── ingest/
│   ├── sources/betha.ts      Betha → modelo normalizado (gastos, licitações, contratos, diárias)
│   ├── pessoal-betha.ts      folha da Betha → salários
│   ├── rules.ts              avisos automáticos
│   ├── export.ts             arquivos do site (ano e mês)
│   └── cache/betha/          dados já convertidos (vão no repositório)
├── scripts/betha_compactar.py
└── tests/                    unitários (npm test) e celular ponta a ponta (npm run test:e2e)
```

## Rodar localmente

```bash
npm ci
for a in 2024 2025 2026; do npm run ingest -- --ano $a --sem-cnpj; done
npm test
NEXT_PUBLIC_BASE_PATH=/olho-vivo-cordilheira-alta npm run build && npm run test:e2e
```
