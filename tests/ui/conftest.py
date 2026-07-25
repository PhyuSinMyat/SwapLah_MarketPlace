"""Shared pytest hooks for tests/ui/*.py.

Every UI test file defines its own local `driver` fixture (headless
Chrome), so this hook doesn't own the driver itself — it just inspects
whatever fixture value pytest already collected for the failing test and,
if one named `driver` is present, saves a screenshot of what the browser
showed at the moment of failure.

Screenshots land in tests/ui/screenshots/, which the ui-test CI job
uploads as a pipeline artifact (see .gitlab-ci.yml) so a failure can be
diagnosed without a display, instead of just a bare assertion message.
"""
import os

import pytest

SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), 'screenshots')


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):  # pylint: disable=unused-argument
    """Save a screenshot to SCREENSHOT_DIR when a `driver`-using test fails.

    `call` is required by pytest's hook signature but unused here — only
    the report `outcome` (yielded below) is needed to check the result.
    """
    outcome = yield
    report = outcome.get_result()

    if report.when != 'call' or not report.failed:
        return

    driver = item.funcargs.get('driver')
    if driver is None:
        return

    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    safe_name = item.name.replace(os.sep, '_').replace('/', '_').replace('::', '__')
    path = os.path.join(SCREENSHOT_DIR, f'{safe_name}.png')
    try:
        driver.save_screenshot(path)
    except Exception:  # pylint: disable=broad-except
        # A screenshot failing to save must never mask the real test
        # failure that triggered it — swallow and move on.
        pass
