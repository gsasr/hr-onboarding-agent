# Agente de onboarding em RH com CrewAI

MVP de um fluxo de onboarding para a **Estação Lume**, empresa fictícia. Ele transforma um pedido simulado em um checklist por função, com responsáveis, prazos, dependências e rastreabilidade até cada política que fundamenta a tarefa.

## Experimente em um minuto

Com Python 3.12, rode os três cenários. O modo de demonstração completa o fluxo com regras determinísticas, sem dependências externas ou chave.

```bash
python onboarding.py completo --demo --formato md
python onboarding.py incompleto --demo
python onboarding.py conflito --demo
```

| Cenário | Entrada fictícia | Resultado esperado |
| --- | --- | --- |
| `completo` | Função de dados e início em 11/01/2027 | Quatro tarefas com referências, aguardando aprovação humana |
| `incompleto` | Função de atendimento sem data de início | Uma pergunta para completar o pedido, com checklist vazio |
| `conflito` | Duas regras aplicáveis exigem datas diferentes para a mesma tarefa | Os IDs das duas políticas são encaminhados para revisão, com checklist vazio |

No caso completo, a tarefa **Preparar o ambiente de treinamento** fica com **TI**, para **09/01/2027**, dois dias corridos antes do início, conforme **LUME-02**. O checklist pode ser exportado em JSON (padrão) ou Markdown (`--formato md`).

## Rodar com CrewAI

Em um ambiente virtual Python 3.12, instale as dependências. Defina `OPENAI_API_KEY` no ambiente da sessão, fora dos arquivos do projeto. O modelo padrão é `openai/gpt-4o-mini` e pode ser alterado por `ONBOARDING_MODEL`.

```bash
python -m pip install -r requirements.txt
python onboarding.py completo --formato json
python -m unittest -v
```

O modo CrewAI envia apenas o catálogo de tarefas fictícias ao provedor. Nos cenários incompleto e conflitante, o fluxo encerra antes de carregar CrewAI ou chamar o modelo.

## Como funciona

```mermaid
flowchart TD
    A[Pedido fictício] --> B[Validação de campos e políticas]
    B -->|Campo ausente ou conflito| C[Pedido de esclarecimento ou revisão]
    B -->|Pedido válido| D[Coordenador CrewAI]
    D --> E[Revisor CrewAI]
    E --> F[Validação de sequência]
    F -->|Sequência válida| G[Checklist para aprovação humana]
    F -->|Sequência inválida| H[Erro de validação]
```

As políticas `LUME-01` a `LUME-05` e a variante de teste `LUME-EX` estão versionadas em [onboarding.py](onboarding.py). Python seleciona as regras aplicáveis e calcula os prazos. O coordenador propõe uma sequência e o revisor recebe o rascunho para corrigir cobertura, ordem e dependências. Ambos devolvem apenas IDs. Após a revisão, o código rejeita tarefas omitidas, inventadas, duplicadas ou fora de ordem. O checklist final reaproveita os valores do catálogo, inclusive responsáveis, datas e referências.

**Validação:** oito testes em Python 3.12, incluindo execução dos dois agentes no CrewAI 1.15.50 com um modelo simulado. O teste de integração usa o framework real e dispensa chamadas externas. A execução com o provedor requer uma chave e pode gerar custo.

O MVP termina na **preparação para revisão humana**. Toda entrada é fictícia, os agentes operam sem ferramentas externas e o fluxo não cadastra pessoas, concede acessos nem dispara mensagens.

Projeto de portfólio de Gabriel Santa Rosa, na interseção de operações de RH e IA aplicada.
