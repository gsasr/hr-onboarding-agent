#!/usr/bin/env python3
"""MVP de onboarding da fictícia Estação Lume. Rode com --help."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
import json
import os
import sys
from typing import Callable


@dataclass(frozen=True)
class Policy:
    id: str
    task_id: str
    task: str
    owner: str
    days: int
    role: str = "todas"
    requires: tuple[str, ...] = ()


POLICY_VERSION = "lume-1.0"
POLICIES = (
    Policy("LUME-01", "kit", "Preparar o kit de boas-vindas", "RH", -2),
    Policy("LUME-02", "ambiente", "Preparar o ambiente de treinamento", "TI", -2),
    Policy("LUME-03", "acolhimento", "Realizar a sessão de acolhimento", "RH", 0,
           requires=("kit",)),
    Policy("LUME-04", "laboratorio", "Apresentar o laboratório fictício de dados",
           "Liderança", 1, "dados", ("ambiente",)),
    Policy("LUME-05", "dupla", "Apresentar a dupla de acompanhamento",
           "Liderança", 2, "atendimento", ("acolhimento",)),
)
CONFLICT = Policy("LUME-EX", "ambiente", "Preparar o ambiente de treinamento", "TI", 1)
QUESTIONS = {
    "funcao": "Qual é a função no cenário fictício (dados ou atendimento)?",
    "inicio": "Qual é a data fictícia de início no formato AAAA-MM-DD?",
}
ROLES = {"dados", "atendimento"}
SCENARIOS = {
    "completo": ({"funcao": "dados", "inicio": "2027-01-11"}, POLICIES),
    "incompleto": ({"funcao": "atendimento"}, POLICIES),
    "conflito": ({"funcao": "dados", "inicio": "2027-01-11"}, POLICIES + (CONFLICT,)),
}

Planner = Callable[[list[dict]], list[str]]


class OnboardingError(ValueError):
    """Falha de validação ou configuração que pode ser exibida no CLI."""


def plan_with_crewai(tasks: list[dict], llm=None) -> list[str]:
    """Proponha e revise a sequência. Os agentes recebem apenas tarefas fictícias."""
    os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
    os.environ.setdefault("OTEL_SDK_DISABLED", "true")
    try:
        from crewai import Agent, Crew, LLM, Process, Task
        from pydantic import BaseModel, ConfigDict
    except ImportError as exc:
        raise OnboardingError("Instale as dependências de requirements.txt.") from exc

    class Plan(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)
        ids: list[str]

    if llm is None:
        if not os.environ.get("OPENAI_API_KEY"):
            raise OnboardingError("Defina OPENAI_API_KEY ou execute o cenário com --demo.")
        llm = LLM(model=os.environ.get("ONBOARDING_MODEL", "openai/gpt-4o-mini"),
                  timeout=45, max_retries=0)

    coordinator = Agent(
        role="Coordenador de onboarding",
        goal="Ordenar as tarefas fictícias para o início da jornada",
        backstory="Você prepara checklists para a empresa fictícia Estação Lume.",
        llm=llm, allow_delegation=False, max_iter=2, verbose=False,
    )
    reviewer = Agent(
        role="Revisor de políticas",
        goal="Verificar cobertura, prazos e dependências do checklist",
        backstory="Você revisa exclusivamente as tarefas fictícias fornecidas.",
        llm=llm, allow_delegation=False, max_iter=2, verbose=False,
    )
    rules = (
        "Inclua cada task_id exatamente uma vez no campo ids. Ordene por prazo "
        "crescente e coloque as dependências antes de suas respectivas tarefas. "
        "Em caso de mesmo prazo, use a ordem que preferir. Não inclua outros campos."
    )
    catalog = json.dumps(tasks, ensure_ascii=False)
    draft = Task(
        description=f"Proponha uma sequência. {rules}\nCatálogo: {catalog}",
        expected_output='JSON com uma lista ids de strings',
        agent=coordinator, output_pydantic=Plan,
    )
    audit = Task(
        description=f"Revise o rascunho e corrija o que for preciso. {rules}\nCatálogo: {catalog}",
        expected_output='JSON com a lista final ids de strings',
        agent=reviewer, context=[draft], output_pydantic=Plan,
    )
    output = Crew(
        agents=[coordinator, reviewer], tasks=[draft, audit],
        process=Process.sequential, memory=False, verbose=False, tracing=False,
    ).kickoff()
    if not isinstance(output.pydantic, Plan):
        raise OnboardingError("A revisão não retornou o formato esperado.")
    return output.pydantic.ids


def build_checklist(request: dict, policies: tuple[Policy, ...], planner: Planner | None = None) -> dict:
    result = {"versao_politicas": POLICY_VERSION, "checklist": []}
    questions = [question for field, question in QUESTIONS.items() if not request.get(field)]
    role, start = request.get("funcao"), request.get("inicio")
    if role and (not isinstance(role, str) or role not in ROLES):
        questions.append(QUESTIONS["funcao"])
    if start:
        try:
            start_date = date.fromisoformat(start)
            if start_date.isoformat() != start:
                questions.append(QUESTIONS["inicio"])
        except (ValueError, TypeError):
            questions.append(QUESTIONS["inicio"])
    if questions:
        return {**result, "status": "esclarecimento_necessario", "perguntas": questions}

    applicable: dict[str, list[Policy]] = defaultdict(list)
    for policy in policies:
        if policy.role in {"todas", role}:
            applicable[policy.task_id].append(policy)
    conflicts = []
    for task_id, variants in applicable.items():
        versions = {(p.task, p.owner, p.days, p.requires) for p in variants}
        if len(versions) > 1:
            conflicts.append({"task_id": task_id, "politicas": [p.id for p in variants]})
    if conflicts:
        return {**result, "status": "conflito_de_politicas", "conflitos": conflicts}

    tasks = {}
    for task_id, variants in applicable.items():
        policy = variants[0]
        tasks[task_id] = {
            "task_id": task_id, "tarefa": policy.task, "responsavel": policy.owner,
            "prazo": (start_date + timedelta(days=policy.days)).isoformat(),
            "depende_de": list(policy.requires), "politicas": [p.id for p in variants],
        }

    if planner is None:
        # Empate resolvido pela ordem das políticas. O mesmo validador vale para ambos os modos.
        order = sorted(tasks, key=lambda task_id: tasks[task_id]["prazo"])
    else:
        # Protege o catálogo canônico mesmo se um adaptador modificar o argumento.
        order = planner(json.loads(json.dumps(list(tasks.values()))))

    if len(order) != len(tasks) or set(order) != set(tasks):
        raise OnboardingError("A sequência omite, inventa ou repete tarefas.")
    seen = set()
    last_due = ""
    for task_id in order:
        task = tasks[task_id]
        if task["prazo"] < last_due or not set(task["depende_de"]).issubset(seen):
            raise OnboardingError("A sequência viola prazos ou dependências.")
        seen.add(task_id)
        last_due = task["prazo"]
    return {
        **result, "status": "aguardando_aprovacao_humana", "funcao": role,
        "inicio": start, "modo": "crewai" if planner is not None else "demo",
        "checklist": [tasks[task_id] for task_id in order],
    }


def to_markdown(result: dict) -> str:
    lines = ["# Onboarding fictício", "", f"Status: `{result['status']}`",
             f"Políticas: `{result['versao_politicas']}`", ""]
    if result["checklist"]:
        lines.extend(["| Tarefa | Prazo | Responsável | Regra |",
                      "| --- | --- | --- | --- |"])
        for task in result["checklist"]:
            sources = ", ".join(task["politicas"])
            lines.append(f"| {task['tarefa']} | {task['prazo']} | {task['responsavel']} | {sources} |")
        lines.extend(["", "Revise o checklist antes de autorizar a execução das tarefas."])
    for question in result.get("perguntas", []):
        lines.append(f"- {question}")
    for conflict in result.get("conflitos", []):
        sources = ", ".join(conflict["politicas"])
        lines.append(f"- Revisar `{conflict['task_id']}`: regras incompatíveis ({sources}).")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cenario", choices=SCENARIOS, help="Escolha uma entrada inteiramente fictícia.")
    parser.add_argument("--demo", action="store_true", help="Execute sem CrewAI e sem API.")
    parser.add_argument("--formato", choices=["json", "md"], default="json")
    args = parser.parse_args()
    request, policies = SCENARIOS[args.cenario]
    try:
        result = build_checklist(request, policies, None if args.demo else plan_with_crewai)
    except OnboardingError as exc:
        print(exc, file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Falha na geração ({type(exc).__name__}).", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.formato == "json"
          else to_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
