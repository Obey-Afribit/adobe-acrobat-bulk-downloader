# Contributing

Thanks for your interest in improving this project! 🎉

## Quick Start

1. **Fork** the repo and create a feature branch:
   ```bash
   git checkout -b feature/your-improvement
   ```
2. **Make your changes** — keep the script self-contained and dependency-light.
3. **Test on a small batch** (3–5 links) before opening a PR.
4. **Open a pull request** describing the change and why it's useful.

## Ideas Looking for Contributors

- 🌍 Headless mode flag (`--headless`)
- ⚡ Concurrent downloads with rate-limiting (e.g., 3 in parallel)
- 📦 Auto-zip the `images/` folder when done
- 📤 Direct upload to SharePoint / S3 / Drive after download
- 🪟 A simple GUI wrapper (Tkinter / PySimpleGUI)
- 🧪 Unit tests with mocked Playwright

## Reporting Bugs

When opening an issue, please include:

- **OS + Python version** (`python --version`)
- **Playwright version** (`pip show playwright`)
- **What you tried** + the full error message
- A **sanitized** `links.txt` sample (replace real UUIDs with `0000...`)

## Code Style

- Follow PEP 8 — `black` formatting is welcome
- Add comments for any Adobe-UI-specific selectors so future devs know the *why*
- Keep the script runnable with **only standard install** + `playwright`

## Reporting Adobe UI Changes

If Adobe changes its viewer UI and breaks the script, please:

1. Open one share link manually in a browser
2. Right-click the Download button → **Inspect**
3. Copy the new HTML and paste it into an issue titled `Adobe UI change: <date>`

That alone makes the fix 10x faster. 🙏

## Code of Conduct

Be kind, be respectful, assume good intent. That's it. ❤️
