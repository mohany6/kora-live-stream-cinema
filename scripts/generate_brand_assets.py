# -*- coding: utf-8 -*-
"""Generate crisp Modaraj 360 brand favicon pack (48, 96, 192 PNG + favicon.ico) via Headless Chrome/Edge."""

from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "blogger_theme" / "assets"

_BROWSER_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "msedge",
)

ICON_HTML = """<!DOCTYPE html>
<html lang="ar">
<head>
<meta charset="UTF-8"/>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: #0b1020;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .badge {
    width: 100vw;
    height: 100vh;
    background: radial-gradient(circle at 30% 20%, #1c2747 0%, #0b1020 75%);
    border-radius: 20%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  svg {
    width: 78%;
    height: 78%;
    display: block;
  }
</style>
</head>
<body>
  <div class="badge">
    <svg viewBox="0 0 120 132" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z" fill="#121528" stroke="#F5B700" stroke-width="8"/>
      <circle cx="60" cy="64" r="24" stroke="#F5B700" stroke-width="6"/>
      <polygon points="60,48 70,56 66,68 54,68 50,56" fill="#F5B700"/>
      <circle cx="88" cy="36" r="8" fill="#E11D48"/>
    </svg>
  </div>
</body>
</html>
"""


def _find_browser() -> str:
    for cand in _BROWSER_CANDIDATES:
        if Path(cand).exists():
            return cand
        resolved = shutil.which(cand)
        if resolved:
            return resolved
    raise RuntimeError("No headless Chrome/Edge browser found to render favicons.")


def _render_square_png(browser: str, html_path: Path, out_png: Path, size: int) -> None:
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--window-size={size},{size}",
        f"--screenshot={out_png}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0 or not out_png.exists():
        raise RuntimeError(f"Failed rendering {out_png.name}: {proc.stderr}")


def _verify_png_dimensions(png_path: Path, expected: int) -> None:
    raw = png_path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{png_path.name} is not a valid PNG")
    w, h = struct.unpack(">II", raw[16:24])
    if (w, h) != (expected, expected):
        raise ValueError(f"{png_path.name} dimensions {w}x{h} != {expected}x{expected}")


def _pack_png_ico(png_48_path: Path, ico_path: Path) -> None:
    png_bytes = png_48_path.read_bytes()
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 48, 48, 0, 0, 1, 32, len(png_bytes), 22)
    ico_path.write_bytes(header + entry + png_bytes)
    if ico_path.read_bytes()[:4] != b"\x00\x00\x01\x00":
        raise ValueError("Invalid ICO header")


def generate_brand_favicons(out_dir: Path = ASSETS_DIR) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    browser = _find_browser()
    with tempfile.TemporaryDirectory() as tmp:
        html_file = Path(tmp) / "favicon.html"
        html_file.write_text(ICON_HTML, encoding="utf-8")
        outputs: dict[str, Path] = {}
        for size in (192, 96, 48):
            target = out_dir / f"modaraj360-icon-{size}.png"
            _render_square_png(browser, html_file, target, size)
            _verify_png_dimensions(target, size)
            outputs[f"png_{size}"] = target

        ico_path = out_dir / "favicon.ico"
        _pack_png_ico(outputs["png_48"], ico_path)
        outputs["ico"] = ico_path
        return outputs


def main() -> int:
    files = generate_brand_favicons()
    for key, path in files.items():
        print(f"[✓] {key}: {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
