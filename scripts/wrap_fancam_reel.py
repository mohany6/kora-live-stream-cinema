"""Transformative 1080x1920 Modaraj 360 Reel Wrapper for Authorized Fan-Cam Clips.

Takes an authorized (CC-BY, creator-permitted, licensed, or original) clip,
places it inside a 1080x1240 studio frame with blurred stadium backdrop, adds
Modaraj 360 broadcast HUD + mandatory @credit attribution, and optionally mixes
an Arabic voiceover track over ducked crowd audio.
"""

from __future__ import annotations

import argparse
import html
from pathlib import Path
import subprocess
import tempfile
from typing import Sequence

CHROME_EXE_CANDIDATES = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
)

VALID_LICENSES = {
    "cc-by": "رخصة Creative Commons (CC-BY)",
    "creator-permission": "بإذن المصوّر الأصلي",
    "licensed": "مرخّص تجارياً",
    "original": "إنتاج حصري — مدرج 360",
}


def build_overlay_html(
    *,
    title: str,
    match_label: str,
    credit: str,
    license_type: str = "creator-permission",
    badge: str = "من المدرجات • دوري أبطال أوروبا",
    cta: str = "تغطية الأهداف والملخصات الرسمية على مدرج 360 — الرابط في أول تعليق ↓",
) -> str:
    """Build a 1080x1920 transparent-center broadcast HUD overlay HTML."""
    clean_credit = (credit or "").strip()
    if not clean_credit:
        raise ValueError("--credit is mandatory for authorized/CC-BY clips.")

    license_label = VALID_LICENSES.get(license_type, VALID_LICENSES["creator-permission"])
    m360_svg = (
        '<svg width="56" height="60" viewBox="0 0 120 132" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z" fill="#121528" stroke="#F5B700" stroke-width="7"/>'
        '<circle cx="60" cy="64" r="24" stroke="#F5B700" stroke-width="5"/>'
        '<polygon points="60,49 69,56 66,67 54,67 51,56" fill="#F5B700"/>'
        '<circle cx="88" cy="36" r="7" fill="#E11D48"/>'
        '</svg>'
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=1080, initial-scale=1"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700&display=swap" rel="stylesheet"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px;
    height: 1920px;
    overflow: hidden;
    background: transparent;
    font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
    color: #F8FAFC;
  }}
  .frame {{
    width: 1080px;
    height: 1920px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .top-hud {{
    height: 340px;
    background: linear-gradient(180deg, rgba(7, 8, 18, 0.98) 0%, rgba(18, 21, 40, 0.95) 85%, rgba(18, 21, 40, 0.88) 100%);
    border-bottom: 3px solid #F5B700;
    padding: 44px 44px 20px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .brand-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .brand h1 {{
    font-size: 34px;
    font-weight: 900;
    color: #FFFFFF;
    line-height: 1.05;
  }}
  .brand span {{
    display: block;
    font-family: 'Chakra Petch', sans-serif;
    font-size: 13px;
    letter-spacing: 2px;
    color: #F5B700;
  }}
  .badge-pill {{
    background: linear-gradient(135deg, #E11D48, #BE123C);
    color: #FFFFFF;
    padding: 10px 22px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 900;
    border: 1px solid rgba(255, 255, 255, 0.25);
  }}
  .title-main {{
    text-align: center;
    font-size: 46px;
    font-weight: 900;
    color: #FFFFFF;
    line-height: 1.18;
  }}
  .match-chip {{
    align-self: center;
    background: rgba(245, 183, 0, 0.16);
    border: 1.5px solid #F5B700;
    color: #F5B700;
    padding: 6px 26px;
    border-radius: 999px;
    font-size: 24px;
    font-weight: 900;
  }}
  .center-window {{
    height: 1240px;
    background: transparent;
  }}
  .bottom-hud {{
    height: 340px;
    background: linear-gradient(0deg, rgba(7, 8, 18, 0.98) 0%, rgba(18, 21, 40, 0.95) 85%, rgba(18, 21, 40, 0.88) 100%);
    border-top: 3px solid #F5B700;
    padding: 24px 44px 48px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    text-align: center;
  }}
  .credit-pill {{
    background: rgba(124, 58, 237, 0.24);
    border: 1px solid rgba(167, 139, 250, 0.55);
    color: #E2E8F0;
    padding: 8px 22px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 800;
  }}
  .credit-pill strong {{ color: #F5B700; }}
  .debate-line {{
    font-size: 30px;
    font-weight: 900;
    color: #FFFFFF;
  }}
  .cta-bar {{
    width: 100%;
    background: linear-gradient(90deg, rgba(245, 183, 0, 0.24), rgba(225, 29, 72, 0.24), rgba(245, 183, 0, 0.24));
    border: 2px solid #F5B700;
    border-radius: 18px;
    padding: 14px 20px;
    font-size: 24px;
    font-weight: 900;
    color: #FFFFFF;
  }}
</style>
</head>
<body>
  <div class="frame">
    <div class="top-hud">
      <div class="brand-row">
        <div class="brand">
          {m360_svg}
          <div>
            <h1>مدرج 360</h1>
            <span>MODARAJ 360 • STANDS POV</span>
          </div>
        </div>
        <div class="badge-pill">{html.escape(badge)}</div>
      </div>
      <div class="title-main">{html.escape(title)}</div>
      <div class="match-chip">{html.escape(match_label)}</div>
    </div>

    <div class="center-window"></div>

    <div class="bottom-hud">
      <div class="credit-pill">🎥 تصوير: <strong>{html.escape(clean_credit)}</strong> • {html.escape(license_label)}</div>
      <div class="debate-line">قيّم هذه اللقطة من 10 في التعليقات! 👇</div>
      <div class="cta-bar">{html.escape(cta)}</div>
    </div>
  </div>
</body>
</html>"""


def _find_chrome() -> str:
    for p in CHROME_EXE_CANDIDATES:
        if p.exists():
            return str(p)
    return "chrome"


def render_overlay_png(html_content: str, out_png: Path) -> Path:
    """Render transparent-center HUD overlay PNG via Headless Chrome."""
    html_path = out_png.with_suffix(".html")
    html_path.write_text(html_content, encoding="utf-8")
    subprocess.run(
        [
            _find_chrome(),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--force-device-scale-factor=1",
            "--default-background-color=00000000",
            "--hide-scrollbars",
            "--window-size=1080,1920",
            "--virtual-time-budget=6000",
            f"--screenshot={out_png}",
            html_path.resolve().as_uri(),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return out_png


def build_ffmpeg_wrap_cmd(
    ffmpeg_exe: str,
    input_video: Path | str,
    overlay_png: Path | str,
    output_mp4: Path | str,
    *,
    voiceover_audio: Path | str | None = None,
) -> list[str]:
    """Build FFmpeg command placing authorized clip inside 1080x1920 Modaraj 360 HUD."""
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        str(input_video),
        "-i",
        str(overlay_png),
    ]

    video_fc = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:4[bg];"
        "[0:v]scale=1080:1240:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:340[base];"
        "[base][1:v]overlay=0:0,fps=30,format=yuv420p[vout]"
    )

    if voiceover_audio is not None:
        cmd.extend(["-i", str(voiceover_audio)])
        audio_fc = (
            "[0:a]volume=0.35[crowd];"
            "[2:a]volume=1.0[vo];"
            "[crowd][vo]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        cmd.extend(
            [
                "-filter_complex",
                f"{video_fc};{audio_fc}",
                "-map",
                "[vout]",
                "-map",
                "[aout]",
            ]
        )
    else:
        cmd.extend(
            [
                "-filter_complex",
                video_fc,
                "-map",
                "[vout]",
                "-map",
                "0:a?",
            ]
        )

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
    )
    return cmd


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wrap authorized fan-cam clip into Modaraj 360 1080x1920 Reel.")
    parser.add_argument("--input", required=True, type=Path, help="Input authorized video path")
    parser.add_argument("--output", required=True, type=Path, help="Output MP4 path")
    parser.add_argument("--title", required=True, help="Arabic Reel headline")
    parser.add_argument("--match", required=True, help="Match scoreboard label")
    parser.add_argument("--credit", required=True, help="Mandatory creator handle or CC-BY source")
    parser.add_argument("--license", default="creator-permission", choices=sorted(VALID_LICENSES.keys()))
    parser.add_argument("--badge", default="من المدرجات • دوري أبطال أوروبا")
    parser.add_argument("--voiceover", type=Path, default=None, help="Optional Arabic voiceover audio track")
    args = parser.parse_args(argv)

    import imageio_ffmpeg

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    args.output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        overlay_png = Path(tmpdir) / "hud_overlay.png"
        html_str = build_overlay_html(
            title=args.title,
            match_label=args.match,
            credit=args.credit,
            license_type=args.license,
            badge=args.badge,
        )
        render_overlay_png(html_str, overlay_png)
        cmd = build_ffmpeg_wrap_cmd(
            ffmpeg_exe,
            args.input,
            overlay_png,
            args.output,
            voiceover_audio=args.voiceover,
        )
        subprocess.run(cmd, check=True)

    print(f"Wrapped Reel saved: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
