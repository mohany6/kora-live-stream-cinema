import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  AntiAdblockPrompt,
  FacebookInAppBrowserBar,
  buildAndroidChromeIntentUrl,
  isFacebookInAppBrowser,
} from "../AdsterraCinemaAds";

const ANDROID_FB_UA =
  "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 [FBAN/EMA;FBLC/ar_AR;FBAV/430.0.0.0;]";
const IOS_FB_UA =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/21A329 [FBAN/FBIOS;FBAV/430.0.0.0;]";
const CHROME_UA =
  "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36";

describe("AdsterraCinemaAds FB IAB & Anti-AdBlock", () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    delete window.__adsterraBlocked;
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    delete window.__adsterraBlocked;
  });

  it("detects Facebook/Instagram In-App Browser user agents and builds Android Chrome intent URLs", () => {
    expect(isFacebookInAppBrowser(ANDROID_FB_UA)).toBe(true);
    expect(isFacebookInAppBrowser(IOS_FB_UA)).toBe(true);
    expect(isFacebookInAppBrowser(CHROME_UA)).toBe(false);

    expect(
      buildAndroidChromeIntentUrl("https://kora-stream-cinema.pages.dev/match/401915367?m=1"),
    ).toBe(
      "intent://kora-stream-cinema.pages.dev/match/401915367?m=1#Intent;scheme=https;package=com.android.chrome;end",
    );
  });

  it("renders Android 1-tap Chrome breakout bar in FB IAB and persists dismiss", () => {
    render(
      <FacebookInAppBrowserBar
        userAgent={ANDROID_FB_UA}
        currentUrl="https://kora-stream-cinema.pages.dev/match/401915367"
      />,
    );

    const openBtn = screen.getByTestId("fb-iab-open-chrome");
    expect(openBtn).toHaveAttribute(
      "href",
      "intent://kora-stream-cinema.pages.dev/match/401915367#Intent;scheme=https;package=com.android.chrome;end",
    );

    fireEvent.click(screen.getByTestId("fb-iab-dismiss"));
    expect(screen.queryByTestId("fb-iab-bar")).not.toBeInTheDocument();
    expect(window.sessionStorage.getItem("kora_fb_iab_dismissed")).toBe("1");
  });

  it("renders iOS Safari hint without Chrome intent button and hides in normal Chrome", () => {
    const { rerender } = render(<FacebookInAppBrowserBar userAgent={IOS_FB_UA} />);
    expect(screen.getByTestId("fb-iab-bar")).toBeInTheDocument();
    expect(screen.queryByTestId("fb-iab-open-chrome")).not.toBeInTheDocument();

    rerender(<FacebookInAppBrowserBar userAgent={CHROME_UA} />);
    expect(screen.queryByTestId("fb-iab-bar")).not.toBeInTheDocument();
  });

  it("shows AntiAdblockPrompt when Adsterra script is blocked alone (even without cosmetic hiding)", () => {
    window.__adsterraBlocked = true;
    render(<AntiAdblockPrompt userAgent={CHROME_UA} checkDelayMs={500} enableNetworkProbe={false} />);

    expect(screen.queryByTestId("anti-adblock-prompt")).not.toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(600);
    });
    expect(screen.getByTestId("anti-adblock-prompt")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("anti-adblock-continue"));
    expect(screen.queryByTestId("anti-adblock-prompt")).not.toBeInTheDocument();
    expect(window.sessionStorage.getItem("kora_anti_adblock_dismissed")).toBe("1");
  });

  it("shows AntiAdblockPrompt when cosmetic bait is hidden alone (via display:none)", () => {
    const origGetComputedStyle = window.getComputedStyle;
    window.getComputedStyle = (el) => {
      if (el && el.className && el.className.includes("adsbox")) {
        return { display: "none", visibility: "hidden" };
      }
      return origGetComputedStyle(el);
    };
    try {
      render(<AntiAdblockPrompt userAgent={CHROME_UA} checkDelayMs={500} enableNetworkProbe={false} />);
      act(() => {
        vi.advanceTimersByTime(600);
      });
      expect(screen.getByTestId("anti-adblock-prompt")).toBeInTheDocument();
    } finally {
      window.getComputedStyle = origGetComputedStyle;
    }
  });

  it("shows AntiAdblockPrompt when adsbygoogle.js network probe rejects", async () => {
    const origFetch = window.fetch;
    window.fetch = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
    try {
      render(<AntiAdblockPrompt userAgent={CHROME_UA} checkDelayMs={500} enableNetworkProbe={true} />);
      await act(async () => {
        await Promise.resolve();
      });
      expect(screen.getByTestId("anti-adblock-prompt")).toBeInTheDocument();
    } finally {
      window.fetch = origFetch;
    }
  });

  it("does not show AntiAdblockPrompt in normal Chrome when no signal fires", async () => {
    const origFetch = window.fetch;
    window.fetch = vi.fn().mockResolvedValue({ ok: true });
    try {
      render(<AntiAdblockPrompt userAgent={CHROME_UA} checkDelayMs={500} enableNetworkProbe={true} />);
      await act(async () => {
        await Promise.resolve();
        vi.advanceTimersByTime(600);
      });
      expect(screen.queryByTestId("anti-adblock-prompt")).not.toBeInTheDocument();
    } finally {
      window.fetch = origFetch;
    }
  });

  it("skips AntiAdblockPrompt inside FB In-App Browser", () => {
    window.__adsterraBlocked = true;
    render(<AntiAdblockPrompt userAgent={ANDROID_FB_UA} checkDelayMs={500} enableNetworkProbe={true} />);
    act(() => {
      vi.advanceTimersByTime(600);
    });
    expect(screen.queryByTestId("anti-adblock-prompt")).not.toBeInTheDocument();
  });
});
