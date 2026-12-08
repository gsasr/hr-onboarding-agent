import io
import json
import os
import unittest
from contextlib import redirect_stdout
from importlib.util import find_spec
from unittest.mock import Mock, patch

import onboarding


class ChecklistTests(unittest.TestCase):
    def test_complete_with_dates_owners_and_sources(self):
        result = onboarding.build_checklist(*onboarding.SCENARIOS["completo"])
        self.assertEqual(result["status"], "aguardando_aprovacao_humana")
        self.assertEqual([row["task_id"] for row in result["checklist"]],
                         ["kit", "ambiente", "acolhimento", "laboratorio"])
        self.assertEqual(result["checklist"][1]["prazo"], "2027-01-09")
        self.assertEqual(result["checklist"][1]["responsavel"], "TI")
        self.assertEqual(result["checklist"][1]["politicas"], ["LUME-02"])
        self.assertIn("LUME-04", onboarding.to_markdown(result))

    def test_incomplete_does_not_call_model(self):
        planner = Mock()
        result = onboarding.build_checklist(*onboarding.SCENARIOS["incompleto"], planner)
        self.assertEqual(result["status"], "esclarecimento_necessario")
        self.assertEqual(result["perguntas"], [onboarding.QUESTIONS["inicio"]])
        self.assertEqual(result["checklist"], [])
        planner.assert_not_called()

    def test_conflict_does_not_call_model(self):
        planner = Mock()
        result = onboarding.build_checklist(*onboarding.SCENARIOS["conflito"], planner)
        self.assertEqual(result["status"], "conflito_de_politicas")
        self.assertEqual(result["conflitos"], [
            {"task_id": "ambiente", "politicas": ["LUME-02", "LUME-EX"]},
        ])
        self.assertEqual(result["checklist"], [])
        planner.assert_not_called()

    def test_atendimento_has_its_own_task_and_iso_date_is_required(self):
        request = {"funcao": "atendimento", "inicio": "2027-01-11"}
        result = onboarding.build_checklist(request, onboarding.POLICIES)
        self.assertEqual(result["checklist"][-1]["task_id"], "dupla")
        for bad_date in ("20270111", "2027-02-30", 20270111):
            result = onboarding.build_checklist({**request, "inicio": bad_date}, onboarding.POLICIES)
            self.assertEqual(result["perguntas"], [onboarding.QUESTIONS["inicio"]])

    def test_rejects_unknown_missing_duplicate_and_late_tasks(self):
        for bad_order in (
            ["kit", "ambiente", "acolhimento", "inventada"],
            ["kit", "ambiente", "acolhimento"],
            ["kit", "ambiente", "acolhimento", "kit"],
            ["kit", "acolhimento", "ambiente", "laboratorio"],
        ):
            with self.subTest(order=bad_order), self.assertRaises(onboarding.OnboardingError):
                onboarding.build_checklist(*onboarding.SCENARIOS["completo"], lambda _: bad_order)

    def test_rejects_dependency_violation_even_when_deadlines_tie(self):
        policies = (
            onboarding.Policy("P-1", "base", "Preparar", "RH", 0),
            onboarding.Policy("P-2", "final", "Finalizar", "RH", 0, requires=("base",)),
        )
        with self.assertRaisesRegex(onboarding.OnboardingError, "dependências"):
            onboarding.build_checklist(
                {"funcao": "dados", "inicio": "2027-01-11"}, policies, lambda _: ["final", "base"],
            )

    def test_cli_demo_writes_parseable_json(self):
        output = io.StringIO()
        with patch("sys.argv", ["onboarding.py", "completo", "--demo"]), redirect_stdout(output):
            self.assertEqual(onboarding.main(), 0)
        self.assertEqual(json.loads(output.getvalue())["modo"], "demo")

    @unittest.skipUnless(find_spec("crewai"), "Instale requirements.txt para testar a integração.")
    def test_real_crewai_sequential_pipeline_with_stubbed_model(self):
        with patch.dict(os.environ, {"OTEL_SDK_DISABLED": "true", "CREWAI_DISABLE_TELEMETRY": "true"}):
            from crewai import BaseLLM

            calls = []

            class FixedLLM(BaseLLM):
                def call(self, messages, **kwargs):
                    calls.append(str(messages))
                    ids = ["kit", "ambiente", "acolhimento", "laboratorio"]
                    return 'Final Answer: ' + json.dumps({"ids": ids})

            llm = FixedLLM(model="offline-test")
            result = onboarding.build_checklist(
                *onboarding.SCENARIOS["completo"], lambda tasks: onboarding.plan_with_crewai(tasks, llm),
            )
        self.assertEqual(result["modo"], "crewai")
        self.assertEqual([row["task_id"] for row in result["checklist"]],
                         ["kit", "ambiente", "acolhimento", "laboratorio"])
        self.assertEqual(len(calls), 2)
        self.assertIn("Proponha", calls[0])
        self.assertIn("Revise", calls[1])
        self.assertIn("laboratorio", calls[1])


if __name__ == "__main__":
    unittest.main()
