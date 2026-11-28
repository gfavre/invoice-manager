from pathlib import Path

import pytest


APP_ROOT = Path(__file__).resolve().parents[2]
TEST_ORIGIN = "http://bta.test"
COMPANY_ID = "issuer"
CLIENT_ID = "client"
RETURNED_CLIENT_ID = "new-client"


@pytest.fixture
def invoice_page(chromium_available):
    from playwright.sync_api import sync_playwright

    company = {
        "id": COMPANY_ID,
        "name": "Test company",
        "enable_vat": True,
        "vat_rate": 0.081,
        "currency": "CHF",
    }
    client = {
        "id": CLIENT_ID,
        "company": COMPANY_ID,
        "name": "Test client [A]",
        "currency": "CHF",
        "vat_rate": 0.081,
        "payment_delay_days": 30,
        "default_hourly_rate": 120,
    }
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <link rel="stylesheet" href="/theme.css">
    <link rel="stylesheet" href="/static/css/app.css"></head><body>
    <div id="app" data-language-code="en" data-user-id="test-user"
         data-create-client-url="/clients/new/" data-clients-url="/api/clients/"
         data-companies-url="/api/companies/" data-invoices-url="/api/invoices/"
         data-client-pk="{CLIENT_ID}"></div>
    <script src="/static/js/chunk-vendors.js"></script>
    <script src="/static/js/app.js"></script></body></html>"""

    def route_request(route):
        url = route.request.url
        if not url.startswith(TEST_ORIGIN):
            return route.abort()
        request_path = url.removeprefix(TEST_ORIGIN).split("?")[0]
        if request_path.startswith("/static/"):
            asset = (
                APP_ROOT / "invoices/static/invoices_app" / request_path.removeprefix("/static/")
            )
            return route.fulfill(path=asset)
        if request_path == "/theme.css":
            return route.fulfill(path=APP_ROOT / "static/css/sb-admin-2.css")
        if request_path.startswith("/invoices/new/"):
            return route.fulfill(
                content_type="text/html",
                body=html.replace(
                    f'data-client-pk="{CLIENT_ID}"',
                    f'data-client-pk="{RETURNED_CLIENT_ID}"'
                    if f"client={RETURNED_CLIENT_ID}" in url
                    else f'data-client-pk="{CLIENT_ID}"',
                ),
            )
        if request_path == "/clients/new/":
            return route.fulfill(content_type="text/html", body="<h1>New client</h1>")
        data = {
            "/api/csrf-token/": {"csrf_token": "test-token"},
            "/api/companies/": {"results": [company]},
            f"/api/companies/{COMPANY_ID}/": company,
            "/api/clients/": {
                "results": [client, {**client, "id": RETURNED_CLIENT_ID, "name": "New client"}]
            },
            f"/api/clients/{CLIENT_ID}/": client,
            f"/api/clients/{RETURNED_CLIENT_ID}/": {
                **client,
                "id": RETURNED_CLIENT_ID,
                "name": "New client",
            },
        }.get(request_path)
        if data is not None:
            return route.fulfill(json=data)
        return route.fulfill(status=503, json={"detail": "Temporarily unavailable"})

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route("**/*", route_request)
        page.goto(f"{TEST_ORIGIN}/invoices/new/")
        page.get_by_label("Title").wait_for()
        yield page
        browser.close()


@pytest.mark.integration
def test_client_detour_restores_unsaved_invoice_in_browser(invoice_page):
    from playwright.sync_api import expect

    page = invoice_page
    title = "Saisie à conserver"
    page.get_by_label("Title").fill(title)
    page.get_by_role("button", name="New client", exact=True).click()
    page.wait_for_url("**/clients/new/?invoice=new&company=issuer")
    page.goto(f"{TEST_ORIGIN}/invoices/new/?client={RETURNED_CLIENT_ID}")
    expect(page.get_by_label("Title")).to_have_value(title)
    expect(page.get_by_role("combobox", name="Client")).to_have_value("New client")


@pytest.mark.integration
def test_typeahead_handles_literal_search_and_keyboard_in_browser(invoice_page):
    page = invoice_page
    client = page.get_by_role("combobox", name="Client")
    client.fill("[")
    page.get_by_role("option", name="Test client [A]", exact=True).wait_for()
    client.press("Enter")
    assert client.input_value() == "Test client [A]"
    assert client.get_attribute("aria-expanded") == "false"
    client.fill("No matching client")
    page.get_by_text("No results found", exact=True).wait_for()
    client.press("Enter")
    assert client.input_value() == "No matching client"


@pytest.mark.integration
def test_invoice_save_failure_is_visible_and_can_be_retried(invoice_page):
    page = invoice_page
    page.get_by_label("Title").fill("Keep this title")
    page.get_by_role("button", name="Add line", exact=True).click()
    page.locator(".lines textarea").fill("Analysis")
    page.locator('.lines input[type="number"]').first.fill("2")
    page.locator('.lines input[type="number"]').last.fill("120")
    save = page.get_by_role("button", name="Save draft", exact=True)
    save.click()
    page.get_by_role("alert").filter(has_text="could not be saved").wait_for()
    assert save.is_enabled()
    assert page.get_by_label("Title").input_value() == "Keep this title"
    page.route(
        "**/api/invoices/",
        lambda route: route.fulfill(
            json={
                "id": "invoice",
                "code": "client-1",
                "url": "/api/invoices/invoice/",
                "preview_url": "/preview/",
            }
        ),
    )
    save.click()
    page.get_by_role("status").filter(has_text="Draft saved.").wait_for()


@pytest.mark.integration
def test_pdf_failure_can_be_retried_without_reloading(chromium_available):
    from playwright.sync_api import sync_playwright

    script = (APP_ROOT / "invoices/templates/invoices/_pdf_download_script.html").read_text()
    script = script.replace("{{ invoice.get_pdf_generation_url|escapejs }}", "/pdf/")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route(
            f"{TEST_ORIGIN}/", lambda route: route.fulfill(body="<html><body></body></html>")
        )
        page.goto(TEST_ORIGIN)
        page.set_content(
            """<button id="download-button"><span class="label">Download</span>
            <span class="loading d-none">Generating</span><span class="error d-none">Retry</span></button>"""
        )
        page.route("**/pdf/", lambda route: route.fulfill(status=503, json={"error": "offline"}))
        page.add_script_tag(content=script.removeprefix("<script>\n").removesuffix("</script>\n"))
        button = page.locator("#download-button")
        button.click()
        page.locator("#download-button.btn-danger").wait_for()
        assert button.is_enabled()
        page.route(
            "**/pdf/", lambda route: route.fulfill(json={"status": "ready", "pdf": "/invoice.pdf"})
        )
        page.route(
            "**/invoice.pdf",
            lambda route: route.fulfill(
                body=b"%PDF-1.4",
                headers={"Content-Disposition": "attachment; filename=invoice.pdf"},
            ),
        )
        with page.expect_download():
            button.click()
        assert button.is_enabled()
        browser.close()


@pytest.mark.integration
def test_company_wizard_stays_on_current_step_after_save_failure(chromium_available):
    from playwright.sync_api import sync_playwright

    html = """<html><head><meta charset="utf-8"></head><body><div id="app" data-language-code="en"
        data-companies-url="/api/companies/" data-iban-url="/api/iban/"
        data-success-url="/dashboard/" data-user-email="test@example.com"></div>
        <script src="/static/js/chunk-vendors.js"></script>
        <script src="/static/js/app.js"></script></body></html>"""

    def route_request(route):
        request_path = route.request.url.removeprefix(TEST_ORIGIN).split("?")[0]
        if request_path.startswith("/static/"):
            asset = (
                APP_ROOT / "companies/static/companies_app" / request_path.removeprefix("/static/")
            )
            return route.fulfill(path=asset)
        if request_path == "/companies/new/":
            return route.fulfill(content_type="text/html", body=html)
        if request_path == "/api/csrf-token/":
            return route.fulfill(json={"csrf_token": "test-token"})
        return route.fulfill(status=503, json={"detail": "Temporarily unavailable"})

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route("**/*", route_request)
        page.goto(f"{TEST_ORIGIN}/companies/new/")
        page.locator("#id_name").fill("Company to keep", timeout=5000)
        page.get_by_label("Address").fill("Rue du Village 1")
        page.get_by_label("Postal code").fill("1272")
        page.get_by_label("City").fill("Genolier")
        next_step = page.get_by_role("button", name="Next", exact=True)
        next_step.click()
        page.get_by_role("alert").filter(has_text="could not be saved").wait_for()
        assert page.locator("#id_name").input_value() == "Company to keep"
        assert next_step.is_enabled()
        assert page.url.endswith("/companies/new/")
        browser.close()
