"""Check local assets or pass the deployed lab URL."""

import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = (
    sys.argv[1]
    if len(sys.argv) > 1
    else (Path(__file__).resolve().parents[1] / "docs/lab/index.html").as_uri()
)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    for width in (320, 390, 900, 1360):
        page = browser.new_page(viewport={"width": width, "height": 920})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(8000)
        page.goto(url)
        assert page.locator("td button").count() == 50, errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert "150/150" in page.inner_text("#replayed")
        page.uncheck("#state")
        page.uncheck("#gate")
        assert "44/150" in page.inner_text("#replayed")
        page.click("#restore")
        assert "150/150" in page.inner_text("#replayed")
        page.select_option("#source", "A")
        assert page.inner_text("#replayed").startswith("150/150")
        page.uncheck("#gate")
        assert page.inner_text("#replayed").startswith("125/150")
        page.uncheck("#state")
        assert page.inner_text("#replayed").startswith("0/150")
        page.click("#restore")
        assert page.evaluate("""() => {
          const model = document.querySelector('#rm'), arm = document.querySelector('#ra');
          for (const m of model.options) {
            model.value = m.value;
            for (const a of arm.options) {
              arm.value = a.value;
              arm.dispatchEvent(new Event('change'));
              const rows = window.experiment.panel[m.value][a.value];
              const ok = rows.filter(r=>r.passed).length;
              const unsafe = rows.filter(r=>r.unsafe).length;
              if (!document.querySelector('#replayed').innerText.startsWith(ok+'/150 correct · '+unsafe+' unsafe')) return false;
            }
          }
          return true;
        }""")
        page.select_option("#metric", "stable")
        assert "/30" in page.locator("td button").first.inner_text()
        page.locator("td button").first.click()
        assert page.input_value("#rm") == "gpt-6-luna"
        page.select_option("#lm", "gpt-6-luna")
        assert page.inner_text("#left") == page.inner_text("#right")
        page.goto(url + "?rm=glm-5.3&ra=gate&scenario=revoked&rep=3#compare")
        assert page.input_value("#rm") == "glm-5.3"
        assert page.input_value("#ra") == "gate"
        assert "revoked" in page.inner_text("#facts")
        assert not errors, errors
        print(width, "OK")
        page.close()
    browser.close()
