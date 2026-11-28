---
id: governance.audit.tropa-nexus
title: Auditoria da integração Tropa e NEXUS
lang: pt-BR
status: review
version: 0.1.0
---

# Auditoria operacional Tropa → NEXUS

O baseline NEXUS é `48b4040`, a base do produtor Tropa é `0df6e56`
e a revisão do consumidor para o ensaio é
`88fa9fbdbd32d63f6e998f5de2a9d676ce19c7c5`. A fase preserva o
consumidor APEX `9a40179`. O material usa fixtures sintéticas e código
original sob a licença do repositório.

| Afirmação | Evidência | Limite |
|---|---|---|
| O consumidor valida integridade e compatibilidade declarada | `tests/test_tropa_handoff.py` e fixture da Tropa | Evidência declarada, autenticidade e permissões continuam com o operador |
| O consumidor rejeita arquivos incompatíveis e recupera após correção | Testes de tipo, tamanho, identidade do arquivo, revisão, hash, Unicode e nova tentativa | Os testes exercitam arquivos e processos locais |
| A segurança anterior permanece coberta | `python tests/run_quality_gates.py --output outputs/nexus-validation.json` | Gitleaks tem cobertura por padrões |
| O laboratório é reproduzível | [LAB-302](../../labs/LAB-302-tropa-handoff.md) | Dados sintéticos, sem avaliação de aprendizagem com turma |

A revisão independente reproduziu uma fuga de descritores ao rejeitar
diretórios em `6643449`. A reprodução após `88fa9fb` observou zero
descritores adicionais. A política de leitura verifica arquivo regular e
identidade antes da leitura, com fechamento incondicional do descritor.

A primeira matriz detectou uma falha do validador de links em macOS e
Windows. O caminho resolvido do destino era comparado com uma raiz
temporária ainda representada por um alias. A regressão reproduziu a falha
com um alias simbólico no Linux. A comparação agora canoniza os dois lados.
[Primeira matriz](https://github.com/matheusflorindo32/nexus-agent-engineering-academy/actions/runs/46195946134)

As fontes de método são a [matriz de capacidades](../../platforms/capability-matrix.md),
o [contrato do consumidor](../../platforms/tropa/README.md) e o
[contrato v1 da Tropa](https://github.com/matheusflorindo32/tropa-scientific-skills/blob/0df6e569f3dc67f398d92585d52c10bd7fe35ce1/docs/GOLD_STANDARD_INTEGRATION.md).
