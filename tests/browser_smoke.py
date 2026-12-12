"""Manual developer check: run against a fresh local service with no key configured."""
from playwright.sync_api import sync_playwright
import sys
from pathlib import Path
import os

url = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8574/"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("FPA_CHROMIUM"),headless=True)
    for width,height in [(1440,950),(390,844),(320,800)]:
        page = browser.new_page(viewport={"width":width, "height":height}, reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url)
        page.locator("#run").wait_for(timeout=5000)
        for english in (True, False):
            if not english:
                page.locator("#language").click()
                page.locator('[data-mode="sample"]').click()
            assert page.locator("html").get_attribute("lang") == ("en" if english else "zh-CN")
            page.locator("#run").wait_for(timeout=5000)
            assert ("No Savant call" if english else "未调用") in page.locator("#hint").inner_text()
            for i in range(1,12):
                page.locator(f'[data-id="M{i:02d}"]').click()
                page.locator("#run").click()
                page.wait_for_selector(".checks table")
                assert page.locator("#number").inner_text()==f"M{i:02d}"
                assert (("Equivalent" if english else "等价") in page.locator(".badge").first.inner_text()) == (i==4)
                if i >= 7:
                    choices = page.locator(".probe input")
                    choices.first.check()
                    assert ("Failed checks" if english else "反例") in page.locator(".probe strong").inner_text()
                    for j in range(1,choices.count()):
                        choices.nth(j).check()
                    assert ("All checks passed" if english else "通过全部") in page.locator(".probe strong").inner_text()
                if english:
                    import re
                    visible = page.locator(".layout").inner_text()
                    assert not re.findall(r"[一-龥]+",visible), (i, re.findall(r"[一-龥]+",visible))
                if i==1:
                    assert "5.1897" in page.locator(".checks").inner_text()
                    page.locator(".chips button").last.click()
                    assert "functional.py#L5717" in page.locator(".excerpt a").get_attribute("href")
                    if len(sys.argv)>2:
                        page.screenshot(path=str(Path(sys.argv[2])/f"audit-{width}.png"),full_page=True)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#about").click()
            page.wait_for_selector("dialog[open]")
            page.keyboard.press("Escape")
            for mode in ("full","retrieval"):
                page.locator(f'[data-mode="{mode}"]').click()
                assert ("No server key" if english else "未配置") in page.locator("#hint").inner_text() or ("Offline" if english else "离线") in page.locator("#hint").inner_text()
                page.locator("#start").click()
                assert "SUBQ_API_KEY" in page.locator("#hint").inner_text()
                assert not page.locator("#run").count()
        assert not errors, errors
        print(f"PASS {width}px: 11 examples in both languages, references, math, dialog, no-key guards")
        page.close()
    browser.close()
