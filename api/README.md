# API de onboarding | Estação Lume

Protótipo local que aplica FastAPI ao [agente de onboarding da Estação Lume](https://github.com/gsasr/hr-onboarding-agent). A API reaproveita `build_checklist` e suas políticas fictícias. A geração é determinística, sem chamadas ao CrewAI ou a modelos. O SQLite persiste as solicitações e as revisões. Use apenas cenários fictícios.

## Rodar os testes

Com Docker Desktop em execução, na raiz do repositório:

```powershell
docker build -f api/Dockerfile --target test -t lume-onboarding-test .
if ($LASTEXITCODE -eq 0) { docker run --rm lume-onboarding-test }
```

O conjunto cobre persistência, concorrência, bloqueios por dados incompletos ou regras conflitantes e o fluxo HTTP com credencial de revisão. Os testes de persistência usam a biblioteca padrão do Python. O alvo Docker `test` executa também o teste HTTP.

## Rodar a API local

```powershell
$env:ONBOARDING_REVIEW_TOKEN = [guid]::NewGuid().ToString('N')
docker build -f api/Dockerfile --target app -t lume-onboarding-api .
if ($LASTEXITCODE -eq 0) {
    docker run --rm -p 127.0.0.1:8001:8000 -v lume-onboarding-data:/data `
        --env ONBOARDING_REVIEW_TOKEN lume-onboarding-api
}
```

Abra [Swagger UI](http://127.0.0.1:8001/docs). O token fica no PowerShell que iniciou a API. Use-o no botão **Authorize** do Swagger para acessar a revisão.

| Chamada | Resultado |
| --- | --- |
| `POST /pedidos`, header `Idempotency-Key: lume-001`, JSON `{"funcao":"dados","inicio":"2027-01-11"}` | `201`, quatro tarefas rastreáveis a políticas, aguardando aprovação humana. |
| Repetir a mesma chamada com a mesma chave | `200`, mesmo ID e o estado mais recente. Alterar a entrada mantendo a chave retorna `409`. |
| `GET /pedidos/{id}` | Exibe plano, estado atual e a decisão registrada, se houver. |
| `POST /pedidos/{id}/revisao`, JSON `{"decisao":"aprovado"}` | Registra a decisão e seu horário. Repetir a mesma decisão é seguro. Tentar revertê-la devolve `409`. |

Omitir `inicio` produz `esclarecimento_necessario`. Enviar `"politicas":"conflito"` ativa o cenário fictício de regras conflitantes. Para corrigir a entrada, envie um novo pedido com outra chave. A revisão registra a aprovação ou rejeição do plano e não dispara tarefas. O token é um controle local para uma única função de revisão. A API não oferece autenticação por pessoa ou isolamento entre organizações.
