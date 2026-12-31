"""Run an end-to-end test from the repository root with Playwright and Chromium."""

import shutil
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright


def check():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which("chromium"))
        p = b.new_page(viewport={"width": 1220, "height": 915})
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.set_default_timeout(8000)
        with subprocess.Popen(
            [sys.executable, "-B", "orders.py"], stdout=subprocess.PIPE, text=True
        ) as proc:
            try:
                p.goto(proc.stdout.readline().split()[1])
                expect(p.locator("#connection")).to_have_text("Local API connected")
                for q, code in [(6, 422), (2, 201), (4, 201)]:
                    p.fill("#units", str(q))
                    p.click("form button")
                    expect(p.locator("#response")).to_contain_text(str(code))
                expect(p.locator(".order")).to_have_count(2)
                p.locator(".order").last.get_by_text("Cancel").click()
                expect(p.locator("#payload")).to_contain_text("cancelled")
                p.locator(".order").last.get_by_text("Retry cancel").click()
                expect(p.locator("#connection")).to_have_text("Local API connected")
                p.select_option("#filter", "DELETE")
                p.locator(".item").nth(1).click()
                p.mouse.move(0, 0)
                p.evaluate("window.scrollTo(0,0)")
                expect(p.locator("#case")).to_contain_text("cancelled")
                p.reload()
                expect(p.locator(".order")).to_have_count(2)
                p.locator(".order").first.get_by_text("Inspect").click()
                expect(p.locator("#endpoint")).to_have_text("GET /orders/2")
                expect(p.locator("#payload")).to_contain_text("1000")
                p.set_viewport_size({"width": 375, "height": 760})
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            finally:
                proc.terminate()
        b.close()
        assert not errors, errors
        print("Browser checks passed.")


if __name__ == "__main__":
    check()
