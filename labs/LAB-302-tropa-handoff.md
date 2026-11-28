---
id: lab.302.tropa-handoff
title: LAB-302 — Handoff Tropa para NEXUS
lang: pt-BR
status: review
version: 0.1.0
---

# LAB-302 — Handoff Tropa → NEXUS

## Missão

Para quem concluiu o [Módulo 03](../course/modules/03-tool-engineering/README.md),
este laboratório demonstra como verificar dois artefatos sintéticos na
fronteira entre projetos. Ao final, você consegue explicar por que um
recibo de integridade exige ainda uma decisão sobre confiança na origem.

## Arquitetura

```mermaid
flowchart LR
  A["Fixtures e manifesto sintéticos"] --> T["CLI Tropa gera prepared"]
  T --> N["CLI NEXUS verifica envelope e bytes"]
  A --> N
  O["Operador fornece revisão e capacidades"] --> N
  N -->|Aceite técnico| V["verified"]
  N -->|Rejeição| E["stderr e saída 2"]
  E -->|Corrigir entrada e repetir| N
```

A CLI Tropa recebe os digests e emite `prepared`. A CLI NEXUS recebe em
separado os artefatos e a revisão confiável. Seu resultado é um recibo
local ou um erro sem conteúdo do artefato.

## Procedimento

Use Python 3.12, duas checkouts irmãs e somente os arquivos sintéticos
do repositório Tropa. A revisão indicada é a base do código produtor do
exercício. As fixtures foram adicionadas depois. Fixe também a revisão
do consumidor indicada na [auditoria](../docs/governance/TROPA_NEXUS_AUDIT.md).

Na raiz da Tropa, em Bash:

```sh
mkdir -p outputs
python -m scripts.tropa_integration nexus-agent-engineering-academy < manifesto-nexus.json > outputs/handoff-nexus.json
python ../nexus-operational/platforms/tropa/consume.py --envelope outputs/handoff-nexus.json --adapter tests/fixtures/nexus/adapter.json --compatibility-matrix tests/fixtures/nexus/compatibility-matrix.json --expected-revision 0df6e569f3dc67f398d92585d52c10bd7fe35ce1 --require-capability local-validation
NEXUS_CHECKOUT=../nexus-operational python -m unittest discover -s tests -p test_nexus_handoff.py -v
```

No PowerShell, crie a pasta `outputs` e canalize
`Get-Content -Raw manifesto-nexus.json` ao produtor. Grave a saída com
`Out-File -Encoding utf8`. Defina `$env:NEXUS_CHECKOUT` antes do unittest.

## Exercícios e gabarito

| Exercício | Gabarito verificável |
|---|---|
| Exija `local-validation` e depois `hosted-invocation` | A primeira tem `S` e produz `verified`. A segunda tem `U`, retorna 2 e deixa stdout vazio |
| Acrescente uma quebra de linha a uma cópia de `compatibility-matrix.json` e repita com o manifesto original | O consumidor informa `SHA-256 mismatch`. Restaurar os bytes originais faz a repetição retornar 0 |
| Informe um SHA Git válido diferente do esperado e compare os diagnósticos | A CLI rejeita a revisão divergente antes de verificar os artefatos |
| Modele um remetente que troca os artefatos e recalcula os hashes | Hashes coerentes com um envelope substituído podem passar. Exija canal autenticado e revisão obtida independentemente |

## Evidências

Anexe o envelope, o recibo, os códigos e a saída do terminal para cada
caso. Registre as revisões Git, o sistema operacional e a versão do Python.
A execução sintética observada devolveu `local-validation: S`,
`hosted-invocation: U` e `status: verified`. As evidências podem ser
reproduzidas em texto, inclusive sem interface gráfica.

## Critérios de aprovação

Atribua 0 a 3 pontos a cada dimensão da
[rubrica transversal](../course/rubrics/transversal-rubric.md). Exija
demonstração do sucesso, dos três casos negativos e da recuperação.
A média para o selo Premium Elite do exercício é 2,5/3, com segurança
e rastreabilidade acima de zero. Registre o revisor e a nota observada.
Pare se o canal, a revisão ou os arquivos forem ambíguos. Preserve as
fixtures e remova apenas cópias temporárias criadas para o exercício.
