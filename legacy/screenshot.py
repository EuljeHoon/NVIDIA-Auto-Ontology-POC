"""Headless check of build/index.html in both modes: no console errors, stepping changes the lit nodes, QA final step shows <mark>.
Run: uv run --with playwright python poc/screenshot.py [--root DIR]"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from ingest import root_arg

root = root_arg().parse_args().root.resolve()
page_path = root / "build" / "index.html"
chrome = Path.home() / ".cache/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-linux64/chrome-headless-shell"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)
    # this sandbox's TLS proxy cert is not in Chromium's store; the page itself is unchanged
    page = browser.new_page(viewport={"width": 1600, "height": 900}, ignore_https_errors=True)
    errors = []
    page.on("console", lambda m: m.type in ("error", "warning") and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_path.as_uri())
    page.wait_for_function("typeof cy !== 'undefined' && cy.nodes().length > 0")
    lit = lambda: page.evaluate("cy.nodes('.lit').map(n => n.id()).sort().join(',')")
    last = lambda: page.text_content("#pos").split(" / ")[0] == "Step " + page.text_content("#pos").split(" / ")[1]

    def walk(label):
        seen = [lit()]
        while not last():
            page.click("#next")
            seen.append(lit())
        assert len(set(seen)) > 3, f"{label}: stepping should change lit nodes, got {seen}"
        return seen

    for persona, q in [("P6", "1"), ("P1", "5"), ("P4", "7")]:
        page.select_option("#persona", persona)
        page.select_option("#question", q)
        seen = walk(f"{persona} q{q}")
        assert page.locator("#panel mark").count() == 1, f"{persona} q{q}: final step should highlight the quote"
        print(f"ok  {persona} q{q}: {len(seen)} steps, {len(set(seen))} distinct lit sets, final: {seen[-1]}")
    page.select_option("#persona", "P6")
    page.select_option("#question", "1")
    page.click("#next")
    assert "Attribute mapping" in page.text_content("#panel h3"), "step 2 should be attribute mapping"
    assert page.locator("#panel td", has_text="action_items.status = 'open'").count() == 1, "attribute table should list the open predicate"
    page.screenshot(path=str(root / "build" / "screenshot-qa.png"))

    page.check("input[value=ingest]")
    page.select_option("#doc", "D1")
    seen = walk("ingest D1")
    assert len(set(seen)) == len(seen), f"ingest D1: every step should light a distinct set, {len(seen)} steps but {len(set(seen))} distinct"
    print(f"ok  ingest D1: {len(seen)} steps, all lit sets distinct")
    page.select_option("#doc", "D1")
    while "Extract facts from" not in page.text_content("#panel h3") or page.locator("#panel mark").count() < 2:
        page.click("#next")
    assert page.locator("#panel caption", has_text="→").count() >= 1, "extraction step should show the extracted rows"
    page.screenshot(path=str(root / "build" / "screenshot-ingest.png"))
    assert not errors, f"console errors: {errors}"
    print(f"ok  no console errors in either mode; wrote build/screenshot-qa.png, build/screenshot-ingest.png")
    browser.close()
