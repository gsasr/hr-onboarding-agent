# Architecture / Arquitetura

> This portfolio project uses **fictional policies, fictional dates, and fictional organizations**. It is not an HR decision service, and it is not affiliated with ValoraLab. / Este projeto de portfólio utiliza **políticas, datas e organizações fictícias**. Não é um serviço de decisão de RH nem pertence à ValoraLab.

## System diagram / Diagrama

```mermaid
flowchart TD
    V[Visitor / Visitante] --> UI[Static web interface / Interface estática]
    UI --> JS[Browser JS: buildChecklist / Motor determinístico]
    JS --> VAL{Input valid? / Entrada válida?}
    VAL -->|No / Não| Q[Clarification / Esclarecimento humano]
    VAL -->|Yes / Sim| POL{Policy conflict? / Conflito?}
    POL -->|Yes / Sim| R[Manual policy resolution / Resolução humana]
    POL -->|No / Não| ORDER[Task selection, dates, dependencies / Regras]
    ORDER --> C[Checklist with policy IDs / Checklist rastreável]
    C --> G[Human approval required / Aprovação humana obrigatória]
    G --> STOP[No execution / Nenhuma ação automática]
    subgraph OPTIONAL [Separate Python CLI / Python CLI separado]
      CLI[onboarding.py --demo] --> CORE[Python build_checklist]
      CLI2[onboarding.py with key] --> AG[Coordinator + Reviewer CrewAI]
      AG --> CORE
    end
    CORE --> G2[Human approval / Revisão humana]
```

## Execution contract / Contrato de execução

| Surface | Real operation / Operação real | AI inference? | API or credentials? |
| --- | --- | --- | --- |
| Static site (`index.html`, `web/app.js`) | Browser runs local JavaScript rules on one of three fictional inputs; a short progress sequence is UI feedback only. / O navegador executa regras JavaScript locais. | **No / Não** | **No / Não** |
| Python `--demo` | Python computes deadlines and policy validation. / Python calcula prazos e valida regras. | **No / Não** | **No / Não** |
| Python optional CrewAI mode | Two real CrewAI agents propose/review task identifiers, followed by mandatory Python validation. / Dois agentes propõem/revisam IDs; o Python valida. | **Yes, only if explicitly invoked / Sim, apenas quando acionado** | **Yes; may incur cost / Sim; pode gerar custo** |
| JSON fixture `docs/demo-contract.json` | Golden test vectors generated from the deterministic scenario contract. / Vetores de teste esperados. | **No / Não** | **No / Não** |

The website **does not** load, run, or claim to simulate language models. The animated steps visualize deterministic validation, not a hidden network call. Results are **calculated on every click**, not simply displayed from the fixture. The fixture exists solely for test parity. No visitor-provided inputs are stored or sent anywhere.

O site **não** executa nem simula modelos de linguagem. A progressão animada apresenta o fluxo de validação e não representa chamadas à IA. Os resultados são **calculados em cada clique**; o JSON funciona apenas como referência para testes. Não há armazenamento ou transmissão de entradas.

## Policy references / Referências às políticas

- `LUME-01`: welcome kit / kit de boas-vindas, `D-2`, RH
- `LUME-02`: training environment / ambiente de treinamento, `D-2`, TI
- `LUME-03`: welcome session / acolhimento, `D+0`, RH, depends on `kit`
- `LUME-04`: data laboratory / laboratório de dados, `D+1`, liderança, role `dados`, depends on `ambiente`
- `LUME-05`: buddy introduction / dupla de acompanhamento, `D+2`, liderança, role `atendimento`, depends on `acolhimento`
- `LUME-EX`: deliberately conflicting environment deadline, `D+1`; test-only / prazo conflitante deliberado, exclusivo de teste

The authoritative Python policy definitions remain in [`onboarding.py`](../onboarding.py). Browser policy definitions in [`web/app.js`](../web/app.js) are mirrored from the public synthetic dataset, with three parity fixtures and automated tests to alert if the implementations diverge. Any policy change must update both implementations and fixtures. / O catálogo Python é a referência; o catálogo JS é espelhado e testado por equivalência.

## Security and privacy / Segurança e privacidade

- No third-party network requests or tracking in the browser application, no cookies, no analytics or CDN assets. / Sem chamadas de rede da aplicação, cookies, analytics ou CDN.
- No forms for visitor personal information and no backend. / Sem formulários de dados pessoais ou backend.
- No API keys, tokens or secret configuration in this repository. / Sem chaves ou credenciais.
- No automated HR action, admissions, emails, approvals, or identity management. / Sem ações de RH automáticas.
- No ValoraLab source material, methodology, assets or brand identity. / Sem ativos, metodologia, fontes ou identidade visual da ValoraLab.
- GitHub Pages hosts a free public **educational portfolio** demonstration, not a SaaS or transactional application. / O Pages hospeda um projeto educacional, não SaaS ou comércio.

## Deployment / Implantação

The site is static. GitHub Pages should use `main` / `(root)`, and open `https://gsasr.github.io/hr-onboarding-agent/`. The repository maintainer must enable Pages under **Settings → Pages → Deploy from a branch → main / (root)** if the Pages service is not already configured; the GitHub content connector cannot change repository Pages settings.

O site é estático. Caso Pages ainda não esteja habilitado, é necessária a configuração gratuita acima. Não afirmamos que a URL está publicada até verificá-la externamente.

## Tests / Testes

```bash
python -m unittest -v             # Python contract; CrewAI integration runs only if installed
node --test tests/web.test.cjs     # Cross-runtime golden parity and fail-closed scenarios
```

For automated browser smoke tests, see `tests/browser_smoke.py` (requires Playwright installed locally; optional). / Para verificação visual, utilize os testes Playwright opcionais.
