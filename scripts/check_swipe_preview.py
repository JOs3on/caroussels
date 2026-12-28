"""Offline smoke test for the Claire swipe demo after rendering."""

from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

DECK = Path(__file__).resolve().parents[1] / "data/carousels/claire-premiere-visite"


def check_files():
    with ZipFile(DECK / "carousel.zip") as archive:
        assert archive.testzip() is None
        images = set()
        for i in range(1, 9):
            name = f"{i:02d}.jpg"
            data = (DECK / name).read_bytes()
            assert archive.read(name) == data
            images.add(data)
            with Image.open(DECK / name) as image:
                assert image.size == (1080, 1350)
                image.load()
        assert len(images) == 8


def test_browser(browser):
    url = (DECK / "index.html").as_uri()
    page = browser.new_page(
        viewport={"width": 1280, "height": 800}, reduced_motion="reduce"
    )
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    counter = page.locator("output")
    expect(counter).to_have_text("1/8")
    assert page.evaluate(
        "Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)"
    )
    expect(page.locator("#prev")).to_be_disabled()
    for i in range(2, 9):
        page.locator("#next").click()
        expect(counter).to_have_text(f"{i}/8")
    expect(page.locator("#next")).to_be_disabled()
    page.keyboard.press("ArrowLeft")
    expect(counter).to_have_text("7/8")
    page.locator("#dots button").nth(1).click()
    expect(counter).to_have_text("2/8")
    page.keyboard.press("Home")
    expect(counter).to_have_text("1/8")
    page.locator("#more").click()
    expect(page.locator("#caption")).to_contain_text("Images générées par IA")
    page.close()
    mobile = browser.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    mobile.on("pageerror", lambda err: errors.append(str(err)))
    mobile.goto(url)
    assert mobile.evaluate("document.body.scrollWidth === innerWidth")
    session = mobile.context.new_cdp_session(mobile)
    y = int(mobile.locator("#strip").bounding_box()["y"] + 230)
    for kind, x in [
        ("touchStart", 330),
        ("touchMove", 240),
        ("touchMove", 140),
        ("touchMove", 60),
        ("touchEnd", None),
    ]:
        session.send(
            "Input.dispatchTouchEvent",
            {"type": kind, "touchPoints": [{"x": x, "y": y}] if x else []},
        )
    expect(mobile.locator("output")).to_have_text("2/8")
    mobile.wait_for_timeout(750)
    expect(mobile.locator("output")).to_have_text("2/8")
    assert not errors, errors
    mobile.close()


if __name__ == "__main__":
    check_files()
    with sync_playwright() as p:
        chrome = p.chromium.launch(channel="chrome")
        test_browser(chrome)
        chrome.close()
    print(
        "Passed: 8 unique exports, ZIP, desktop navigation, caption and mobile touch swipe."
    )
