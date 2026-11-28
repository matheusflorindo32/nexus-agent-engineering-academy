---
id: platform.tropa.handoff
title: Adapter local Tropa v1
lang: pt-BR
status: review
version: 0.1.0
reviewed_at: 2026-11-28
---

# Consumidor NEXUS do handoff Tropa v1

Use Python 3.12 e os caminhos locais dos três arquivos revisados. Obtenha
o SHA Git completo esperado pelo canal autorizado, de forma independente do
envelope. O produtor Tropa fornece o envelope `prepared` com os digests
de `adapter` e `compatibility-matrix`. O NEXUS aceita arquivos regulares
UTF-8, com limite de 8 KiB para o envelope e 1 MiB por artefato.

```sh
python platforms/tropa/consume.py --envelope handoff.json --adapter adapter.json --compatibility-matrix compatibility-matrix.json --expected-revision SHA_REVISADO --require-capability local-validation
```

## Contratos dos artefatos

| Campo | `adapter` | `compatibility-matrix` |
|---|---|---|
| `schema` | `nexus.adapter.v1` | `nexus.compatibility-matrix.v1` |
| `adapter_id` | Identificador minúsculo, 1–64 caracteres ASCII alfanuméricos ou hifens, início alfanumérico | Idêntico ao descritor |
| `adapter_version` | Três componentes numéricos com até seis dígitos cada, sem zeros iniciais | Idêntico ao descritor |
| `capabilities` | Lista de 1 a 64 identificadores únicos, com o mesmo formato do ID | Mapa com exatamente os mesmos identificadores |

Cada linha da matriz tem `status` e uma referência textual `evidence`
de até 2.048 caracteres. Todos os estados com exceção de `U` exigem
uma referência não vazia. A legenda `S`, `P`, `N`, `U` e `A` segue
a matriz NEXUS. Quando fornecido, cada `--require-capability` precisa
ter estado `S`. [Matriz de capacidades](../capability-matrix.md)

## Evidência e fronteira de confiança

A saída `verified` afirma que a revisão declarada coincidiu com a esperada,
os digests corresponderam aos bytes, os schemas e a matriz foram aceitos
e os requisitos explícitos têm estado `S`. As referências de evidência
são tratadas como texto. A revisão humana confirma seu conteúdo, a
autenticidade da origem e as permissões. O comando usa a biblioteca padrão,
lê somente os caminhos fornecidos e preserva as entradas. A saída contém
identificadores, status e digests. Erros de dados retornam 2 em stderr sem
emitir recibo. Depois de corrigir a entrada, repita o comando.

| Conceito NEXUS | Suporte verificado | Limite |
|---|---|---|
| Contrato local | Suportado pelas CLIs e regressões | Python 3.12 na matriz |
| Evidência de compatibilidade | Validação estrutural e política de requisitos | Links e resultado da evidência exigem análise |
| Checkpoint | Repetição sem estado escrito pela CLI | O operador restaura arquivos em conflito |
| Aprovação humana | O operador fornece revisão e requisitos | A CLI não consulta ACLs nem autentica o produtor |
| Tracing | Recibo JSON e códigos de saída locais | Sem telemetria automática |

[LAB-302](../../labs/LAB-302-tropa-handoff.md) · [Auditoria operacional](../../docs/governance/TROPA_NEXUS_AUDIT.md)
