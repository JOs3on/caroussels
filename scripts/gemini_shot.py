"""Single-shot Gemini website pilot. No submission without --live and --max-submissions 1."""

import argparse
import asyncio
import base64
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from check_gemini_catalogues import ROOT, check, read
from PIL import Image, ImageOps

PRIVATE = ROOT / "data/gemini-web"
MODE = 'button[aria-label="Deselect Images"]'
DOWNLOAD = """(() => {
 const reply = document.querySelector('model-response');
 if (!reply || document.querySelector('button[aria-label*="Stop"]')) return false;
 const images = reply.querySelectorAll('button.image-button img');
 if (images.length!==1 || !images[0].naturalWidth) return false;
 let controls = [...reply.querySelectorAll('button')].filter(x =>
    /download full size|download image|download full-size/i.test(x.ariaLabel||x.title||''));
 if (!controls.length) {
    const more = reply.querySelectorAll('button[aria-label="More options"]');
    if (more.length!==1) return false;
    if (more[0].getAttribute('aria-expanded')!=='true') {
        more[0].click();
        return false;
    }
    const menu = document.getElementById(more[0].getAttribute('aria-controls'));
    if (!menu) return false;
    controls = [...menu.querySelectorAll('button')].filter(
        x=>/^Download( full size)?$/i.test(x.innerText.trim()));
 }
 if (controls.length!==1 || controls[0].disabled) return false;
 if (CLICK) controls[0].click();
 return true;
})()"""


def worker():
    sibling = Path(
        os.environ.get("DATA_PIPELINE_DIR", ROOT.parent / "Data_pipeline")
    ).resolve()
    sys.path.insert(0, str(sibling))
    os.environ.setdefault("GEMINI_WEB_PROFILE_DIR", str(sibling / "gemini_profile"))
    import gemini_automation as g

    return g


def digest(data):
    return hashlib.sha256(data).hexdigest()


def selection(shot):
    persona = {"CL": "claire", "NO": "noemie"}[shot[:2]]
    folder = ROOT / "data/personas" / persona
    check(ROOT, persona, shot[:2], local=True)
    row = next((r for r in read(folder, "manifest") if r["shot_id"] == shot), None)
    if not row or row["batch"] != "pilot":
        raise ValueError("Select one pilot shot")
    ref = ROOT / row["reference_path"]
    with Image.open(ref) as im:
        mime = Image.MIME[im.format]
    data = ref.read_bytes()
    key = digest(b"web-images-v1\0" + row["prompt"].encode() + b"\0" + data)
    return row, data, mime, key


def record(db, key, state, **details):
    with db:
        db.execute(
            "UPDATE shots SET state=?, updated=?, details=? WHERE id=?",
            (state, time.time(), json.dumps(details), key),
        )
    print(state, flush=True)


def store_image(file, row, original, key):
    data = file.read_bytes()
    if digest(data) == digest(original):
        raise ValueError("Identical reference bytes returned")
    with Image.open(file) as im:
        ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[im.format]
        photo = ImageOps.exif_transpose(im)
        photo.load()
        w, h = photo.size
    stem = ROOT / row["output_stem"]
    stem.parent.mkdir(parents=True, exist_ok=True)
    if stem.parent.resolve() != stem.parent:
        raise ValueError("Output must remain in the persona folder")
    path = stem.with_name(stem.name + "-" + key[:12] + ext)
    if path.exists() and path.read_bytes() != data:
        raise FileExistsError(path)
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=stem.parent, delete=False) as temp:
            temp.write(data)
        try:
            os.link(temp.name, path)
        finally:
            Path(temp.name).unlink()
    return {
        "output": str(path.relative_to(ROOT)),
        "sha256": digest(data),
        "width": w,
        "height": h,
        "crop_needed": w * 5 != h * 4,
        "enough_pixels": w >= 1080 and h >= 1350,
    }


async def prepare(g, page, row, photo, directory):
    await g.wait_for_composer(page)
    if not await page.evaluate(
        """!!document.querySelector('a[href*="accounts.google.com/SignOutOptions"]')"""
    ):
        raise RuntimeError("Sign in to the dedicated Gemini profile first")
    upload = await page.select(g.UPLOAD, timeout=6)
    await upload.click()
    for _ in range(20):
        if await page.evaluate("""(() => {
            const item=[...document.querySelectorAll('gem-menu-item')].find(
               x=>x.innerText.trim()==='Create image');
            if(!item) return false;
            item.click(); return true;
        })()"""):
            break
        await asyncio.sleep(0.25)
    if not await page.select(MODE, timeout=8):
        raise RuntimeError("Images mode unavailable")
    await g.attach(page, [photo], directory)
    composer = await g.wait_for_composer(page)
    await composer.focus()
    await page.send(g.uc.cdp.input_.insert_text(text=row["prompt"]))
    # The image composer exposes a thumbnail without its original filename.
    with Image.open(next(Path(directory).iterdir())) as reference:
        width, height = reference.size
    for _ in range(80):
        ready = await page.evaluate(f"""(() => {{
            const attachments = document.querySelectorAll('button[aria-label="Remove attachment"]');
            const img = attachments[0]?.closest('.mdc-evolution-chip__text-label')?.querySelector('img');
            return attachments.length === 1 && img?.complete && img.naturalWidth === {width}
                && img.naturalHeight === {height} && !!document.querySelector({json.dumps(g.SEND)});
        }})()""")
        if ready:
            break
        await asyncio.sleep(0.5)
    else:
        raise RuntimeError(
            "Expected exactly one matching preview and an enabled Send button"
        )
    # Quill renders one paragraph per line, including blank lines.
    actual = await page.evaluate(
        f"Array.from(document.querySelector({json.dumps(g.COMPOSER)}).children,x=>x.textContent).join('\\n')"
    )
    if actual.strip() != row["prompt"].strip():
        raise RuntimeError(f"Prompt mismatch ({len(actual)} vs {len(row['prompt'])})")
    if not await page.select(MODE, timeout=2) or await page.evaluate(
        "!!document.querySelector('model-response')"
    ):
        raise RuntimeError("Expected Images mode in a fresh chat")
    send = await page.select(g.SEND, timeout=3)
    if not send:
        raise RuntimeError("Send unavailable")
    print(
        "Preflight passed: one original attached, exact prompt, image mode", flush=True
    )
    return send


async def download(g, browser, page, folder):
    folder.mkdir(parents=True, exist_ok=False)
    events = {}

    def progress(event):
        events[event.guid] = event.state

    browser.connection.add_handler(g.uc.cdp.browser.DownloadProgress, progress)
    await browser.connection.send(
        g.uc.cdp.browser.set_download_behavior(
            behavior="allow", download_path=str(folder), events_enabled=True
        )
    )
    if not await page.evaluate(DOWNLOAD.replace("CLICK", "true")):
        raise RuntimeError("Download control changed")
    async with asyncio.timeout(90):
        while True:
            files = list(folder.iterdir())
            if "canceled" in events.values():
                raise RuntimeError("Browser canceled download")
            if (
                len(files) == 1
                and files[0].suffix.lower()
                in (
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".webp",
                )
                and (not events or list(events.values()) == ["completed"])
            ):
                return files[0]
            await asyncio.sleep(0.5)


async def live(db, row, data, mime, key, resume):
    g = worker()
    if mime not in g.IMAGE_EXTENSIONS or len(data) > g.MAX_IMAGE_BYTES:
        raise ValueError("Reference type or size unsupported")
    if (g.PROFILE / "SingletonLock").is_symlink():
        raise RuntimeError("Dedicated Chrome profile locked")
    photo = g.Photo(mime=mime, data=base64.b64encode(data).decode())
    browser = await g.launch(visible=True)
    try:
        page = await browser.get(g.URL + ("/" + resume if resume else ""), new_tab=True)
        if not resume:
            with tempfile.TemporaryDirectory() as directory:
                async with asyncio.timeout(70):
                    send = await prepare(g, page, row, photo, directory)
                    with db:
                        db.execute(
                            "INSERT INTO shots VALUES(?,?,?,?,?)",
                            (key, row["shot_id"], "pending", time.time(), "{}"),
                        )
                    await send.click()
                    print("Sent once", flush=True)
                    await asyncio.sleep(2)
        chat = resume
        for i in range(90):
            path = await page.evaluate("location.pathname")
            if not chat and re.fullmatch(r"/app/[a-zA-Z0-9_-]+", path):
                chat = path.split("/")[-1]
                record(db, key, "submitted", chat=chat)
            if await page.evaluate(DOWNLOAD.replace("CLICK", "false")):
                break
            if i % 8 == 7:
                print(
                    await page.evaluate("""JSON.stringify({
                replies:document.querySelectorAll('model-response').length,
                labels:[...document.querySelectorAll('model-response button')].map(x=>x.ariaLabel).filter(Boolean),
                text:document.querySelector('model-response')?.innerText?.slice(0,120)
                })"""),
                    flush=True,
                )
            await asyncio.sleep(2)
        else:
            raise RuntimeError(
                "No single download control. Check existing conversation."
            )
        folder = PRIVATE / key / str(time.time_ns())
        record(db, key, "downloading", chat=chat, folder=str(folder))
        file = await download(g, browser, page, folder)
        result = store_image(file, row, data, key)
        record(db, key, "review", chat=chat, **result)
        print(json.dumps(result))
    finally:
        await g.close_browser(browser)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument(
        "--resume", action="store_true", help="Only download a previous result"
    )
    parser.add_argument("--max-submissions", type=int, choices=[0, 1], default=0)
    args = parser.parse_args()
    if not re.fullmatch(r"(CL|NO)-00[1-6]", args.shot):
        parser.error("Expected pilot ID CL-001 through CL-006 or NO-001 through NO-006")
    row, data, mime, key = selection(args.shot)
    print(args.shot, row["reference_path"], row["output_stem"], flush=True)
    PRIVATE.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(PRIVATE / "jobs.sqlite3")
    db.execute(
        "CREATE TABLE IF NOT EXISTS shots(id TEXT PRIMARY KEY, shot TEXT, state TEXT, updated REAL, details TEXT)"
    )
    prior = db.execute("SELECT state,details FROM shots WHERE id=?", (key,)).fetchone()
    chat = None
    if prior:
        details = json.loads(prior[1])
        if prior[0] == "review":
            if digest((ROOT / details["output"]).read_bytes()) != details["sha256"]:
                raise ValueError("Cached output changed")
            print("Cache hit, zero sends", details["output"])
            return
        chat = details.get("chat")
        if not args.resume or not chat:
            parser.error(
                "Pending job. Reconcile existing conversation before any further send."
            )
    if args.resume and not chat:
        parser.error("No saved chat to resume")
    if not args.live and not args.resume:
        print("Dry run: one new submission required")
        return
    if args.live and args.max_submissions != 1:
        parser.error("Live pilot requires --max-submissions 1")
    asyncio.run(live(db, row, data, mime, key, chat))


if __name__ == "__main__":
    main()
