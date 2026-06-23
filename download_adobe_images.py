"""
download_adobe_images_v3.py
===========================
v3 - uses Adobe's actual "..." (triple-dot) menu -> "Download this file" flow,
which is the real UI for these share links (discovered from the page HTML).

Note: Adobe labels the menu item "Download the PDF" generically even when the
shared asset is a JPG. The downloaded file is still the original JPG.

Setup (one-time)
----------------
    pip install playwright
    playwright install chromium

Run
---
    python download_adobe_images_v3.py

No Adobe account needed - just close the sign-in tab in Chromium and press
Enter when the script asks.

Resumable: re-running skips files already saved in ./images/.
Any links that ultimately fail are written to failed.txt.
"""

import asyncio
import os
import re
import sys
from pathlib import Path

from playwright.async_api import async_playwright, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR    = Path(__file__).parent.resolve()
LINKS_FILE  = BASE_DIR / "links.txt"
IMAGES_DIR  = BASE_DIR / "images"
PROFILE_DIR = BASE_DIR / "adobe_profile"
FAILED_LOG  = BASE_DIR / "failed.txt"

MAX_RETRIES         = 2
RETRY_BACKOFF_SEC   = 3
NAV_TIMEOUT_MS      = 30_000
TRIPLEDOT_TIMEOUT_MS = 30_000
MENUITEM_TIMEOUT_MS  = 10_000
DOWNLOAD_TIMEOUT_MS  = 45_000


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_pairs(path: Path):
    if not path.exists():
        sys.exit(f"Cannot find {path}. Put links.txt next to this script.")
    pairs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or "|" not in line:
            continue
        name, url = line.split("|", 1)
        pairs.append((name.strip(), url.strip()))
    return pairs


def triple_dot_button(page):
    # Primary: data-testid Adobe uses. Fallback: aria-label match.
    return page.locator(
        ", ".join([
            '[data-testid="triple-dot-dropdown"]',
            'button[aria-label*="other file options" i]',
        ])
    ).first


def download_menu_item(page):
    # The menu item is literally labeled "Download the PDF" by Adobe even for JPGs.
    return page.locator(
        ", ".join([
            '[data-testid="menu-item-Download the PDF"]',
            '[aria-label="Download the PDF"]',
            'li[role="menuitem"][aria-label*="ownload" i]',
            'li[role="menuitem"]:has-text("Download this file")',
            'li[role="menuitem"]:has-text("Download")',
        ])
    ).first


async def dismiss_banners(page):
    """Quick best-effort: cookie/continue dialogs. Never fatal."""
    for label in ("Accept all", "Accept", "Got it", "Continue", "View"):
        try:
            btn = page.get_by_role("button", name=re.compile(label, re.I))
            if await btn.count() > 0:
                await btn.first.click(timeout=1_500)
        except Exception:
            pass


async def download_one(context, filename: str, url: str) -> bool:
    target = IMAGES_DIR / filename
    if target.exists() and target.stat().st_size > 0:
        return True

    page = await context.new_page()
    try:
        # 1. Navigate
        await page.goto(url, wait_until="load", timeout=NAV_TIMEOUT_MS)

        # 2. Dismiss any popups (fast, non-fatal)
        await dismiss_banners(page)

        # 3. Wait for and click the "..." menu
        dots = triple_dot_button(page)
        await dots.wait_for(state="visible", timeout=TRIPLEDOT_TIMEOUT_MS)
        await dots.click()

        # 4. Wait for menu to appear, then click "Download this file"
        item = download_menu_item(page)
        await item.wait_for(state="visible", timeout=MENUITEM_TIMEOUT_MS)

        # 5. Click inside expect_download and save with the original filename
        async with page.expect_download(timeout=DOWNLOAD_TIMEOUT_MS) as dl_info:
            await item.click()
        download = await dl_info.value
        await download.save_as(str(target))
        return True
    finally:
        await page.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
async def main():
    IMAGES_DIR.mkdir(exist_ok=True)
    PROFILE_DIR.mkdir(exist_ok=True)

    pairs = load_pairs(LINKS_FILE)
    total = len(pairs)
    print(f"Loaded {total} links from {LINKS_FILE.name}")
    print(f"Saving to: {IMAGES_DIR}")
    print(f"Using profile: {PROFILE_DIR}\n")
    print("NOTE: No Adobe account required. If a sign-in tab opens, just")
    print("      close it (or ignore it) and press Enter here to start.\n")

    succeeded = skipped = failed = 0
    failures = []

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            accept_downloads=True,
            viewport={"width": 1400, "height": 900},
        )

        # Warm-up page so banners/cookies can be accepted once and stick.
        warmup = await context.new_page()
        try:
            await warmup.goto("https://acrobat.adobe.com/", wait_until="load", timeout=NAV_TIMEOUT_MS)
        except Exception:
            pass
        print("Press ENTER here when ready to start downloading...")
        try:
            input()
        except EOFError:
            pass
        await warmup.close()

        for i, (filename, url) in enumerate(pairs, 1):
            target = IMAGES_DIR / filename
            if target.exists() and target.stat().st_size > 0:
                print(f"[{i:3d}/{total}] SKIP  {filename} (already on disk)")
                skipped += 1
                continue

            attempt = 0
            while True:
                attempt += 1
                try:
                    await download_one(context, filename, url)
                    size_kb = target.stat().st_size // 1024
                    print(f"[{i:3d}/{total}] OK    {filename}  ({size_kb} KB)")
                    succeeded += 1
                    break
                except Exception as e:
                    short = str(e).splitlines()[0][:120]
                    if attempt <= MAX_RETRIES:
                        print(f"[{i:3d}/{total}] retry {filename} #{attempt}: {short}")
                        await asyncio.sleep(RETRY_BACKOFF_SEC)
                        continue
                    print(f"[{i:3d}/{total}] FAIL  {filename}: {short}")
                    failed += 1
                    failures.append(f"{filename}|{url}")
                    break

        await context.close()

    if failures:
        FAILED_LOG.write_text("\n".join(failures) + "\n", encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"  Total:    {total}")
    print(f"  Saved:    {succeeded}")
    print(f"  Skipped:  {skipped}")
    print(f"  Failed:   {failed}" + (f"  -> see {FAILED_LOG.name}" if failed else ""))
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted by user - rerun the script to resume.")
