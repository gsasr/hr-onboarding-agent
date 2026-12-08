"""Verify the real application locally or at a published URL with Playwright."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = json.loads((ROOT / "docs/demo-contract.json").read_text(encoding="utf-8"))
OUTCOMES = {
    "completo": "Checklist preparado",
    "incompleto": "Informação pendente",
    "conflito": "Conflito identificado",
}


def verify(browser, url, viewport, mobile, evidence):
    context = browser.new_context(
        viewport=viewport, is_mobile=mobile, has_touch=mobile, reduced_motion="reduce"
    )
    page = context.new_page()
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    response = page.goto(url, wait_until="load")
    assert response is None or response.ok, response
    assert page.title() == "Onboarding Lab | Applied AI for HR"
    assert page.locator(".scenario-card").count() == 3

    for scenario, title in OUTCOMES.items():
        page.locator(f"[data-scenario={scenario}]").click()
        page.locator("#run-btn").click()
        page.locator("#result-title").get_by_text(title, exact=True).wait_for()
        expected = EXPECTED["scenarios"][scenario]["result"]
        assert page.locator("tbody tr").count() == len(expected["checklist"])
        if scenario == "incompleto":
            assert page.get_by_text(expected["perguntas"][0], exact=True).is_visible()
        if scenario == "conflito":
            sources = " × ".join(expected["conflitos"][0]["politicas"])
            assert page.get_by_text(f"Políticas incompatíveis: {sources}").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as download:
            page.locator("#export-btn").click()
        assert download.value.suggested_filename == f"estacao-lume-{scenario}.json"
        assert json.loads(download.value.path().read_text(encoding="utf-8")) == expected
        if evidence:
            device = "mobile" if mobile else "desktop"
            page.screenshot(path=evidence / f"{device}-{scenario}.jpg", full_page=True)

    base = url.rsplit("/", 1)[0] + "/"
    assert all(request.startswith((base, "blob:", "data:")) for request in requests), requests
    assert not context.cookies()
    assert not errors, errors
    context.close()
    print(f"{'mobile' if mobile else 'desktop'}: 3 scenarios, exports, layout and network PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=(ROOT / "index.html").as_uri())
    parser.add_argument("--browser", help="Path to a local Chromium-compatible browser")
    parser.add_argument("--evidence", type=Path, help="Directory for fresh screenshots")
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=args.browser, chromium_sandbox=True
        )
        verify(browser, args.url, {"width": 1440, "height": 940}, False, args.evidence)
        verify(browser, args.url, {"width": 390, "height": 844}, True, args.evidence)
        browser.close()


if __name__ == "__main__":
    main()
