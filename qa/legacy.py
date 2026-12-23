"""Check the packaged v1 UI against a running loopback instance."""

import os
import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--no-sandbox"]
    )
    page = b.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(sys.argv[1])
    for case in ("CLM-2026-0417", "CLM-2026-0412", "complaint"):
        page.locator('[data-view="cases"]').click()
        row = page.locator(
            'tr[data-case*="0417"]'
            if case.endswith("0417")
            else 'tr[data-case*="0412"]'
            if case.endswith("0412")
            else 'tr[data-case]:not([data-case^="CLM"])'
        )
        case_id = row.get_attribute("data-case")
        row.click()
        page.locator("#runAnalysis").click()
        page.locator("[data-tab=timeline] .tab-count").last.wait_for()
        for view in ["timeline", "evidence", "agents", "decision"]:
            page.locator(f'[data-tab="{view}"]').click()
        page.locator("#approverInput").fill("Reviewer-01")
        with page.expect_response(lambda r: r.url.endswith("/approve")) as response:
            page.locator("#approveBtn").click()
        print(case_id, "review HTTP", response.value.status)
        assert response.value.ok
    page.locator("#langZh").click()
    page.locator('[data-view="audit"]').click()
    page.get_by_text("Reviewer-01", exact=True).first.wait_for()
    print("Chinese audit visible. JS errors", errors)
    assert not errors
    b.close()
