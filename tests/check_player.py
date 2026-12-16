"""Optional browser smoke test: python tests/check_player.py [--site URL] [--channel msedge]."""

import argparse
import csv
import json
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))


def progress(page, seconds):
    page.wait_for_function(
        """t => {
            const v = document.querySelector('video');
            return v.videoWidth > 0 && v.readyState >= 2 && !v.paused &&
                   v.currentTime > t + .23 && v.currentTime < t + 5;
        }""",
        arg=seconds,
        timeout=30000,
    )


def check(page, site):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(site, wait_until="domcontentloaded")
    page.locator("#poster").click()
    progress(page, 0)
    page.locator("#play").click()
    assert page.locator("video").evaluate("v=>v.paused")
    for idx, entry in enumerate(CATALOG):
        key = entry["id"]
        plan = json.loads((ROOT / f"examples/{key}.json").read_text(encoding="utf8"))
        page.locator(".card").nth(idx).click()
        progress(page, 0)
        info = page.locator("video").evaluate("v=>[v.duration,v.videoWidth,v.videoHeight,v.currentSrc]")
        assert info[3].endswith("/media/" + key + ".mp4"), info
        assert abs(info[0] - plan["frames"] / plan["fps"]) < .06, info
        assert page.locator("#title").text_content() == plan["title"]
        assert page.locator(".marker").count() == len(entry["chapters"])
        n = entry["chapters"][-2][0]
        target = plan["video"][n-1]["start"] / plan["fps"]
        page.locator(".marker").nth(-2).click()
        progress(page, target)
        page.locator("#play").click()
        page.locator('[data-view="shots"]').click()
        assert page.locator(".marker").count() == len(plan["video"])
        page.locator("#prev").click()
        page.wait_for_function("() => !document.querySelector('video').seeking")
        assert page.locator("#counter").text_content().startswith(f"{n-1:02d} /")
        page.locator("#next").click()
        page.wait_for_function("() => !document.querySelector('video').seeking")
        assert page.locator("#counter").text_content().startswith(f"{n:02d} /")
        page.locator('[data-view="recipe"]').click()
        assert page.locator(".lesson").count() == 4
        with page.expect_download() as event:
            page.locator("#csv").click()
        with tempfile.TemporaryDirectory() as dest:
            path = Path(dest) / "shots.csv"
            event.value.save_as(path)
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))
            assert len(rows) == len(plan["video"]) + 1
            assert int(rows[-1][2]) == plan["frames"]
        print(key, info[:3], "jump", target, "shots", len(rows)-1, flush=True)
    option = page.locator("#filters button").last
    option.click()
    assert page.locator(".card:visible").count() == sum(
        e["category"] == option.text_content() for e in CATALOG
    )
    page.set_viewport_size({"width": 375, "height": 825})
    page.goto(site.split("#")[0] + "#ring/21")
    page.wait_for_function("""() => {
        const v = document.querySelector("video");
        return v.paused && !v.seeking && v.readyState >= 2 && Math.abs(v.currentTime - 763/30) < .05;
    }""")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#slow").click()
    page.locator("#play").click()
    progress(page, 763/30)
    assert page.locator("video").evaluate("v=>v.playbackRate") == 0.5
    assert not errors, errors
    print("Mobile deep link, half speed and console OK")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", default=(ROOT/"docs/index.html").as_uri())
    cli.add_argument("--channel")
    args = cli.parse_args()
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=args.channel, headless=True, args=["--mute-audio"])
        try:
            check(browser.new_page(viewport={"width":1366, "height":850}), args.site)
        finally:
            browser.close()
