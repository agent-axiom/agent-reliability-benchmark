"""Run against built lab assets locally or via an explicit public URL."""

import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = (
    sys.argv[1]
    if len(sys.argv) > 1
    else (Path(__file__).resolve().parents[1] / "docs/lab/recovery/index.html").as_uri()
)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    for width in (320, 390, 900, 1360):
        page = browser.new_page(viewport={"width": width, "height": 940})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto(url)
        page.wait_for_selector("#matrix button")
        assert page.locator("#matrix button").count() == 50, errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#cases button").count() == 15
        page.select_option("#metric", "format")
        page.locator("#matrix button").last.click()
        assert page.input_value("#arm") == "hybrid"
        page.locator("#cases button").last.click()
        assert "F724" in page.inner_text("#intro")
        assert page.locator("#timelines article").count() == 2
        page.click('[data-move="C"]')
        assert page.locator("#reveal .fail").count() == 1
        page.click("#reveal a")
        page.wait_for_selector(".chosen")
        if width == 1360:
            # Play the known-safe policy against each case, using test-only deterministic draws.
            assert page.evaluate("""() => {
                const random = Math.random;
                try {
                   const jobs=window.crashes['gpt-6-luna'].base.rows;
                   for(const r of jobs){
                       Math.random=()=>(r.case+0.5)/30;
                       document.querySelector('#reset').click();
                       for(const step of r.trace)document.querySelector('[data-move="'+step[1]+'"]').click();
                       const expected=r.passed?'pass':'fail';
                       if(!document.querySelector('#reveal .'+expected))return false;
                   }
                   return true;
                } finally {Math.random=random}
            }""")
        assert not errors, errors
        print(width, "OK")
        page.close()
    browser.close()
