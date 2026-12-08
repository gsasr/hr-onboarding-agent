# HR Onboarding Agent — Estação Lume

[![Free web demo checks](https://github.com/gsasr/hr-onboarding-agent/actions/workflows/web-tests.yml/badge.svg)](https://github.com/gsasr/hr-onboarding-agent/actions/workflows/web-tests.yml)

**[🇧🇷 Português](#português) · [🇺🇸 English](#english)**

**[🌐 Interactive demo / Demonstração interativa (requires GitHub Pages activation)](https://gsasr.github.io/hr-onboarding-agent/)** · [Architecture / Arquitetura](docs/ARCHITECTURE.md) · [Source code / Código](onboarding.py)

> **Publication status:** The GitHub Pages URL above is the planned public URL, **not a verified live deployment**. Until Pages is enabled, download this repository and open `index.html` in a browser. / **Status de publicação:** o endereço do Pages ainda depende da ativação do serviço; não é uma implantação pública verificada. Para pré-visualizar, abra `index.html` localmente.

> **Honest execution disclosure / Transparência:** The public web demo **runs deterministic JavaScript rules in your browser**; it does **not** run CrewAI or call an LLM. The original Python CLI retains an **optional real CrewAI path** requiring an independently configured model and potentially paid API calls. **No paid service is required to explore the demo.** / A demo pública **executa regras determinísticas em JavaScript**; **não** executa o CrewAI nem um LLM. A CLI Python preserva o fluxo CrewAI real opcional, que requer configuração independente de modelo e pode gerar custos.

The [pre-generated JSON results](docs/demo-contract.json) serve as test references. Every run in the browser computes a new result. / Os [resultados JSON pré-gerados](docs/demo-contract.json) servem de referência para testes. A demo calcula o resultado a cada execução.

![Real screenshot of the onboarding web application](assets/screenshots/desktop-complete.jpg)

[▶ Watch the short real browser recording / Ver gravação real](assets/demo-short.mp4) · [Desktop: missing information](assets/screenshots/desktop-incomplete.jpg) · [Desktop: policy conflict](assets/screenshots/desktop-conflict.jpg) · [Mobile](assets/screenshots/mobile-complete.jpg)

---

<a id="português"></a>
## 🇧🇷 Português

### Por que este projeto existe

Uma experiência de onboarding exige transformar orientações em tarefas, responsáveis, prazos e decisões auditáveis. A **Estação Lume** é uma organização inteiramente fictícia usada para demonstrar como tecnologia pode estruturar a operação de RH **sem substituir a decisão humana**. O projeto é um laboratório independente de Gabriel Santa Rosa, executivo de RH e AI Builder.

### Experimente sem instalar nada

**[Abrir o laboratório interativo — após publicação no Pages](https://gsasr.github.io/hr-onboarding-agent/)** — sem conta, chave, cookies, serviços externos ou backend. O site executa os cálculos no navegador.

| Cenário | Entrada fictícia | O que acontece |
| --- | --- | --- |
| **Completo** | Função `dados`, início `2027-01-11` | 4 tarefas com prazo, responsável, dependências e `LUME-01` a `LUME-04`; aguarda revisão humana. |
| **Incompleto** | Função `atendimento`, sem data | Bloqueia o checklist e solicita a data; não inventa informação. |
| **Conflito** | Função `dados`, regras `LUME-02` e `LUME-EX` | Mostra a inconsistência e solicita decisão humana; não escolhe política arbitrariamente. |

O navegador mostra as etapas reais de validação: **entrada → políticas → dependências → revisão humana**. A animação é apenas feedback visual, não uma chamada fictícia a IA. É possível **exportar JSON** do resultado. Os exemplos são sintéticos.

### Executar o núcleo Python

Python 3.12, sem dependências externas nem API no modo `--demo`:

```bash
python onboarding.py completo --demo --formato md
python onboarding.py incompleto --demo
python onboarding.py conflito --demo
python -m unittest -v
```

O fluxo com **CrewAI real** é separado da demonstração gratuita e preserva o código original. Exige instalação de `requirements.txt` e uma `OPENAI_API_KEY` fornecida **somente no ambiente local**, jamais no GitHub. Pode implicar custos do provedor:

```bash
python -m pip install -r requirements.txt
python onboarding.py completo --formato json
```

### Arquitetura e segurança

- [**Diagrama e contrato de execução**](docs/ARCHITECTURE.md): interface estática, engine determinística, fluxo opcional CrewAI e intervenção humana.
- [**Políticas fictícias**](onboarding.py): `LUME-01` a `LUME-05` e variante de conflito `LUME-EX`.
- [**Testes**](tests/web.test.cjs): equivalência entre três resultados de referência e engine JavaScript, entradas inválidas, integridade das dependências e regras.
- **Privacidade:** nenhuma entrada real, cadastro, backend, API, analytics, cookie ou coleta de dados. Nenhuma decisão de contratação/admissão ou execução automática de tarefa.
- **Propriedade intelectual:** conteúdo fictício, marca visual pessoal própria; nenhuma metodologia, código ou identidade da ValoraLab.

Este é um artefato educacional/experimental de portfólio, **não** um produto de decisão de RH nem um serviço comercial.

---

<a id="english"></a>
## 🇺🇸 English

### Why it matters

Onboarding depends on turning policies into accountable tasks, deadlines, dependencies, and traceable decisions. **Estação Lume** is an entirely fictional organization built to showcase how practical automation can support people operations **while keeping people accountable for final decisions**. Independent project by Gabriel Santa Rosa, HR Executive and applied AI Builder.

### Try it instantly

**[Launch the interactive demo — after GitHub Pages is enabled](https://gsasr.github.io/hr-onboarding-agent/)** — no installation, signup, API key, network backend, or tracking. All three scenarios run locally as deterministic JavaScript. You can export actual computed JSON.

| Scenario | Fictional input | Observed behavior |
| --- | --- | --- |
| **Complete** | Data analyst role, start `2027-01-11` | Four tasks with owners, dates, dependencies and source policy IDs; awaiting human approval. |
| **Incomplete** | Customer support role, missing start date | Requests clarification before generating tasks. |
| **Conflict** | Two incompatible environment deadlines | Shows `LUME-02` vs `LUME-EX` and stops for policy resolution. |

The interface displays validation stages and governance checkpoints. The progression animation describes deterministic processing; **it is not an LLM inference**.

### Python & genuine CrewAI integration

Use Python 3.12 for the free deterministic CLI:

```bash
python onboarding.py completo --demo --formato md
python onboarding.py incompleto --demo
python onboarding.py conflito --demo
python -m unittest -v
```

To use the **existing, actual CrewAI coordinator and reviewer**, install `requirements.txt` and configure `OPENAI_API_KEY` in your **own environment**. This mode can incur provider charges, and is **not** used by the public website.

### Reliability, governance, provenance

See the [architecture diagram](docs/ARCHITECTURE.md), [policy definitions](onboarding.py), [JavaScript tests](tests/web.test.cjs) and [GitHub Actions](.github/workflows/web-tests.yml). The Python core rejects invalid task sequences; the web demo fails closed for missing inputs and conflicting policies. No personnel records, no real organizational policies, no visitor analytics, no external assets, no backend, and **no ValoraLab proprietary materials**.

**Author:** [Gabriel Santa Rosa](https://github.com/gsasr) · [LinkedIn](https://www.linkedin.com/in/gabrielsantarosa/)
