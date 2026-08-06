import pytest


def _chromium_launch_error():
    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            browser.close()
    except Exception as exc:  # noqa: BLE001 - any failure means "not available"
        return exc
    return None


@pytest.fixture(scope="session")
def chromium_available():
    """Skip the test if Playwright's Chromium isn't installed.

    Keeps PDF-rendering integration tests runnable in a plain dev venv
    (where they're skipped) while still running for real wherever Chromium
    is available, e.g. the project's Docker images.
    """
    try:
        import playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")

    error = _chromium_launch_error()
    if error is not None:
        pytest.skip(f"Playwright Chromium is not available: {error}")
