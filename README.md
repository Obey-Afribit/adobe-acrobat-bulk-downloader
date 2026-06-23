# 📥 Adobe Acrobat Bulk Downloader

> Automate downloading dozens (or hundreds) of files shared via Adobe Acrobat
> "view-only" share links — without clicking through each one manually.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Playwright](https://img.shields.io/badge/playwright-chromium-green)
![License](https://img.shields.io/badge/license-MIT-brightgreen)
![Status](https://img.shields.io/badge/status-active-success)

---

## 😩 The Problem

Ever received an email with **120+ Adobe Acrobat share links** (`https://acrobat.adobe.com/id/urn:aaid:sc:EU:...`) and been told to "just download them all"?

These links aren't direct file URLs — they open Adobe's web viewer where you have
to click a **"…" menu → "Download this file"** for each one. With 100+ files,
that's an hour of soul-crushing clicking. 😫

`wget`, `curl`, and browser image-downloader extensions **don't work** here —
they just fetch the HTML viewer page, not the actual file.

## 💡 The Solution

This script uses **Playwright** to drive a real Chromium browser through Adobe's
two-click download flow, automatically saving each file with its original name.

## ✨ Features

- 🎯 **Two-click flow automation** — handles Adobe's "…" menu → "Download this file" pattern
- 🔁 **Resumable** — skips files already downloaded, just rerun after a crash
- 🔄 **Auto-retry** — 2 retries per link with exponential backoff
- 📝 **Failure logging** — writes failed links to `failed.txt` for targeted retry
- 🔐 **Persistent browser profile** — sign in to Adobe once (if needed), session persists
- 📊 **Progress reporting** — live `[12/121] OK IMG_1748.JPG (847 KB)` output
- 🛡️ **Multiple selector fallbacks** — resilient to small Adobe UI tweaks
- 📁 **Preserves original filenames** — `IMG_1737.JPG` stays `IMG_1737.JPG`

## 📋 Table of Contents

- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Usage](#-usage)
- [Input File Format](#-input-file-format)
- [How It Works](#-how-it-works)
- [Troubleshooting](#-troubleshooting)
- [Project Structure](#-project-structure)
- [Contributing](#-contributing)
- [License](#-license)

## 🔧 Prerequisites

- **Python 3.9 or newer** — check with `python --version`
- **~200 MB free disk space** for Chromium browser
- **A list of Adobe Acrobat share URLs** (you'll need to provide these)

## 🚀 Installation

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/adobe-acrobat-bulk-downloader.git
cd adobe-acrobat-bulk-downloader
```

### 2. (Recommended) Create a virtual environment
```bash
# Windows
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

> 💡 **Windows PowerShell tip**: if activation is blocked, run once:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

### 3. Install dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

## ▶️ Usage

### 1. Create your `links.txt`
Copy `links.example.txt` to `links.txt` and replace the entries with your
real Adobe share links (see [Input File Format](#-input-file-format)).

### 2. Run the downloader
```bash
python download_adobe_images.py
```

### 3. Follow the prompts
- A Chromium window opens at `acrobat.adobe.com`
- If you have an Adobe account, sign in (it persists for future runs)
- If you don't, just **close the sign-in tab** — public links don't require auth
- Switch back to the terminal and **press Enter**

### 4. Walk away ☕
The script processes each link, saving files to `./images/`. Typical speed is
~10 seconds per file. Live progress:
```
[  1/121] OK    IMG_1737.JPG  (812 KB)
[  2/121] OK    IMG_1738.JPG  (903 KB)
[  3/121] retry IMG_1739.JPG #1: Timeout 30000ms exceeded.
[  3/121] OK    IMG_1739.JPG  (756 KB)
...
============================================================
  Total:    121
  Saved:    121
  Skipped:  0
  Failed:   0
============================================================
```

### 5. Resume after interruption
If the script crashes or you Ctrl+C, just rerun it — it skips files already
present in `./images/`.

## 📄 Input File Format

`links.txt` is **pipe-separated** with one entry per line:

```
ORIGINAL_FILENAME|ADOBE_SHARE_URL
```

Example:
```
IMG_1737.JPG|https://acrobat.adobe.com/id/urn:aaid:sc:EU:87b42b44-d0db-4b49-a7b2-66aa9edbc7ba
IMG_1738.JPG|https://acrobat.adobe.com/id/urn:aaid:sc:EU:1380ccdf-8835-4054-b87f-c56742ed4770
report_Q3.pdf|https://acrobat.adobe.com/id/urn:aaid:sc:EU:abcd1234-5678-90ef-ghij-klmnopqrstuv
```

- The **filename before `|`** is what the downloaded file will be saved as
- The **URL after `|`** is the Adobe share link from your email
- Lines starting with `#` or blank lines are ignored

> 📂 See [`links.example.txt`](links.example.txt) for a working template.

## 🔍 How It Works

Adobe Acrobat's share viewer doesn't expose direct download URLs. Instead, the
download flow is:

1. **Click the "…" (triple-dot) button** in the toolbar
   → `[data-testid="triple-dot-dropdown"]`
2. **A dropdown menu appears** → click **"Download this file"**
   → `[data-testid="menu-item-Download the PDF"]` *(yes, labeled "PDF" even for JPGs — Adobe quirk)*
3. Browser triggers a native download which Playwright captures via `expect_download()`

The script tries multiple selectors as fallbacks in case Adobe tweaks the UI:

```python
download_button = page.locator(", ".join([
    '[data-testid="triple-dot-dropdown"]',
    'button[aria-label*="other file options" i]',
])).first
```

## 🛠 Troubleshooting

### `Timeout 30000ms exceeded` on the first file
- **Slow connection?** Bump `NAV_TIMEOUT_MS` in the config section.
- **Adobe changed its UI?** Open one link manually, inspect the download button,
  and add the new selector to `triple_dot_button()` or `download_menu_item()`.

### Some links go to `failed.txt`
Just rerun the script — it'll skip the ones already saved and only retry the
failures. For persistent failures, copy them to a fresh `links.txt` and run again.

### "Could not locate the Download button" on every link
You're likely not authenticated. Delete the `adobe_profile/` folder, rerun,
and sign in to Adobe in the Chromium window before pressing Enter.

### Wrong Adobe account signed in
Delete `adobe_profile/` and rerun — it'll prompt for sign-in again.

### Files download but with wrong names
Check that your `links.txt` is **pipe-separated** (`|`), not comma- or tab-separated.

## 📁 Project Structure

```
adobe-acrobat-bulk-downloader/
├── download_adobe_images.py    # The main script
├── links.example.txt           # Sample input format
├── links.txt                   # YOUR input file (gitignored)
├── requirements.txt            # Python dependencies
├── images/                     # Downloaded files (gitignored)
├── adobe_profile/              # Browser session (gitignored)
├── failed.txt                  # Links that failed (gitignored)
├── README.md                   # This file
├── LICENSE                     # MIT
├── CONTRIBUTING.md             # How to contribute
└── .gitignore                  # Excludes sensitive data
```

## 🤝 Contributing

Contributions are very welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

Some ideas for improvements:
- 🌍 Headless mode support
- ⚡ Parallel downloads (with rate-limiting)
- 📦 Auto-zip output folder
- 📤 Direct upload to SharePoint / S3 / Google Drive after download
- 🐧 Test on macOS / Linux and document any differences

## 📜 License

[MIT](LICENSE) — free to use, modify, and distribute. Just don't blame me if
Adobe changes their UI. 😅

## 🙏 Acknowledgments

- [Playwright](https://playwright.dev/python/) for making browser automation a joy
- Everyone who's ever had to download 121 files one by one — this is for you 💪

## 👤 Author

**Obey Musimbo** — AI Engineer

Built out of frustration with manually clicking 121 Adobe share links for an
intranet gallery upload. Now it's yours. ☕

---

⭐ **If this saved you an hour of clicking, star the repo!**
