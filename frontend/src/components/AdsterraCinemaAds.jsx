import { useEffect, useState } from "react";

const FB_IAB_RE = /FBAN|FBAV|FB_IAB|Instagram/i;
const ANDROID_RE = /Android/i;

export function isFacebookInAppBrowser(
  ua = typeof navigator !== "undefined" ? navigator.userAgent || "" : "",
) {
  return FB_IAB_RE.test(ua);
}

export function buildAndroidChromeIntentUrl(
  href = typeof window !== "undefined" ? window.location.href : "",
) {
  if (!href) return "";
  try {
    const parsed = new URL(href);
    const scheme = parsed.protocol.replace(":", "") || "https";
    return `intent://${parsed.host}${parsed.pathname}${parsed.search}#Intent;scheme=${scheme};package=com.android.chrome;end`;
  } catch {
    return "";
  }
}

function getViewportTier() {
  if (typeof window === "undefined") return "desktop";
  const w = window.innerWidth || 1024;
  if (w >= 1536) return "2xl";
  if (w >= 768) return "desktop";
  if (w >= 640) return "tablet";
  return "mobile";
}

function useViewportTier() {
  const [tier, setTier] = useState(getViewportTier);
  useEffect(() => {
    function onResize() {
      setTier(getViewportTier());
    }
    window.addEventListener("resize", onResize, { passive: true });
    return () => window.removeEventListener("resize", onResize);
  }, []);
  return tier;
}

export const ADSTERRA_CINEMA_UNITS = {
  banner160x300: { key: "afe112f7261d84594814c43048d77082", width: 160, height: 300 },
  banner160x600: { key: "de8d99155898f835951bc3067c4645db", width: 160, height: 600 },
  banner300x250: { key: "dbeda2ede69b7607aa4c6629cc26253b", width: 300, height: 250 },
  banner320x50: { key: "575806130fcce56bed34dd9fc88b4543", width: 320, height: 50 },
  banner468x60: { key: "d0ff1775a86df3f2aec6ec4fb7cd2f8c", width: 468, height: 60 },
  banner728x90: { key: "4c9417da7d5cb7ca587d52f75456a247", width: 728, height: 90 },
  nativeId: "4bebde0fd244becd6c12b116b5e307cc",
  smartlinkUrl: "https://budgetezy.org/4/650d3c460151fee926ac4c54a92c2f8a",
  secondarySmartlinkUrl: "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e",
};

/**
 * Renders an Adsterra atOptions iframe banner inside a sandboxed srcDoc iframe
 * so it loads cleanly with zero window.atOptions collision and zero CLS.
 */
export function AdsterraIframeBanner({ adKey, width, height, label = "إعلان" }) {
  const srcDoc = `<!doctype html>
<html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;overflow:hidden;background:transparent;display:flex;align-items:center;justify-content:center;}</style></head>
<body>
<script>
  atOptions = {
    'key' : '${adKey}',
    'format' : 'iframe',
    'height' : ${height},
    'width' : ${width},
    'params' : {}
  };
</script>
<script data-cfasync="false" src="https://czernik.org/22/${adKey}"></script>
</body></html>`;

  return (
    <div
      data-testid={`adsterra-banner-${adKey}`}
      className="flex flex-col items-center justify-center"
    >
      {label ? (
        <span className="mb-1 text-[9px] font-semibold tracking-wider text-slate-400/80">
          {label}
        </span>
      ) : null}
      <iframe
        title={`ad-${adKey}`}
        srcDoc={srcDoc}
        width={width}
        height={height}
        scrolling="no"
        frameBorder="0"
        loading="lazy"
        style={{ width: `${width}px`, height: `${height}px`, border: 0, overflow: "hidden" }}
        className="rounded-xl bg-slate-900/40"
      />
    </div>
  );
}

/** Responsive Top Leaderboard: mounts ONLY the unit matching the active viewport */
export function TopResponsiveBanner() {
  const tier = useViewportTier();
  const unit =
    tier === "mobile"
      ? ADSTERRA_CINEMA_UNITS.banner320x50
      : tier === "tablet"
        ? ADSTERRA_CINEMA_UNITS.banner468x60
        : ADSTERRA_CINEMA_UNITS.banner728x90;
  return (
    <div data-testid="cinema-top-leaderboard" className="my-3 flex w-full justify-center overflow-hidden">
      <AdsterraIframeBanner adKey={unit.key} width={unit.width} height={unit.height} />
    </div>
  );
}

/** Desktop Side Rails (2xl+ only so they never overlap the stream player or mount on smaller screens) */
export function DesktopSideRails() {
  const tier = useViewportTier();
  if (tier !== "2xl") return null;
  return (
    <>
      <aside
        aria-label="إعلان جانبي أيمن"
        className="fixed right-3 top-24 z-20 flex flex-col items-center"
      >
        <AdsterraIframeBanner
          adKey={ADSTERRA_CINEMA_UNITS.banner160x600.key}
          width={160}
          height={600}
        />
      </aside>
      <aside
        aria-label="إعلان جانبي أيسر"
        className="fixed left-3 top-24 z-20 flex flex-col items-center"
      >
        <AdsterraIframeBanner
          adKey={ADSTERRA_CINEMA_UNITS.banner160x300.key}
          width={160}
          height={300}
        />
      </aside>
    </>
  );
}

/** 300x250 Medium Rectangle between match info and tabs */
export function MediumRectBanner() {
  return (
    <div data-testid="cinema-rect-300x250" className="my-4 flex w-full justify-center">
      <AdsterraIframeBanner
        adKey={ADSTERRA_CINEMA_UNITS.banner300x250.key}
        width={300}
        height={250}
      />
    </div>
  );
}

/** Pre-player compact banner: 468x60 desktop/tablet, 320x50 mobile (single active mount) */
export function PrePlayerBanner() {
  const tier = useViewportTier();
  const unit = tier === "mobile" ? ADSTERRA_CINEMA_UNITS.banner320x50 : ADSTERRA_CINEMA_UNITS.banner468x60;
  return (
    <div data-testid="cinema-pre-player-banner" className="my-2 flex w-full justify-center overflow-hidden">
      <AdsterraIframeBanner adKey={unit.key} width={unit.width} height={unit.height} />
    </div>
  );
}

/** Bottom responsive leaderboard below tabs: single active mount */
export function BottomTabsBanner() {
  const tier = useViewportTier();
  const unit =
    tier === "mobile"
      ? ADSTERRA_CINEMA_UNITS.banner320x50
      : tier === "tablet"
        ? ADSTERRA_CINEMA_UNITS.banner468x60
        : ADSTERRA_CINEMA_UNITS.banner728x90;
  return (
    <div data-testid="cinema-bottom-banner" className="my-4 flex w-full justify-center overflow-hidden">
      <AdsterraIframeBanner adKey={unit.key} width={unit.width} height={unit.height} />
    </div>
  );
}

/** High-CTR Native Banner directly below the stream player */
export function NativeBannerSlot() {
  useEffect(() => {
    const scriptId = `adsterra-native-${ADSTERRA_CINEMA_UNITS.nativeId}`;
    if (document.getElementById(scriptId)) return;
    const s = document.createElement("script");
    s.id = scriptId;
    s.async = true;
    s.setAttribute("fetchpriority", "high");
    s.setAttribute("data-cfasync", "false");
    s.onerror = () => {
      window.__adsterraBlocked = true;
    };
    s.src = `https://czernik.org/21/${ADSTERRA_CINEMA_UNITS.nativeId}`;
    document.body.appendChild(s);
  }, []);

  return (
    <div
      data-testid="cinema-native-banner"
      className="my-4 w-full overflow-hidden rounded-2xl border border-slate-800/60 bg-slate-900/40 p-3 text-center"
    >
      <span className="mb-2 block text-[10px] font-semibold text-slate-400">محتوى مقترح</span>
      <div id={`container-${ADSTERRA_CINEMA_UNITS.nativeId}`} />
    </div>
  );
}

/** Dismissible Sticky 320x50 Mobile Footer Banner (single unique 320x50 mount on mobile/tablet <768px) */
export function StickyMobileBanner() {
  const tier = useViewportTier();
  const [dismissed, setDismissed] = useState(() => {
    try {
      return typeof window !== "undefined" && window.sessionStorage.getItem("kora_cinema_sticky_closed") === "1";
    } catch {
      return false;
    }
  });

  if (dismissed || tier === "desktop" || tier === "2xl") return null;

  function handleClose() {
    setDismissed(true);
    try {
      window.sessionStorage.setItem("kora_cinema_sticky_closed", "1");
    } catch {}
  }

  return (
    <div
      data-testid="cinema-sticky-mobile"
      className="fixed inset-x-0 bottom-0 z-40 flex items-center justify-center border-t border-slate-700/70 bg-slate-950/95 px-2 pt-1.5 pb-[max(0.375rem,env(safe-area-inset-bottom))] backdrop-blur md:hidden"
    >
      <div className="relative flex items-center justify-center">
        <AdsterraIframeBanner
          adKey={ADSTERRA_CINEMA_UNITS.banner320x50.key}
          width={320}
          height={50}
          label=""
        />
        <button
          type="button"
          onClick={handleClose}
          aria-label="إغلاق الإعلان"
          className="absolute -top-3 left-0 flex h-6 w-6 items-center justify-center rounded-full border border-slate-600 bg-slate-900 text-xs font-bold text-slate-300 shadow hover:bg-slate-800 hover:text-white"
        >
          ✕
        </button>
      </div>
    </div>
  );
}

/** High-converting Adsterra Smartlink VIP Backup Server buttons right below the player */
export function SmartlinkVipButton() {
  return (
    <div className="my-3 flex flex-wrap items-center justify-center gap-2.5">
      <a
        href={ADSTERRA_CINEMA_UNITS.smartlinkUrl}
        target="_blank"
        rel="noopener noreferrer nofollow"
        data-testid="cinema-smartlink-vip"
        className="inline-flex items-center justify-center gap-2 rounded-2xl border border-amber-400/50 bg-gradient-to-r from-amber-500/20 via-emerald-500/20 to-sky-500/20 px-5 py-3 text-xs font-black text-amber-300 shadow-lg shadow-amber-500/10 transition hover:scale-[1.02] hover:border-amber-400 hover:text-white sm:text-sm"
      >
        <span>⚡</span>
        <span>تشغيل السيرفر الاحتياطي فائق السرعة (VIP 4K بدون تقطيع) ↗</span>
      </a>
      <a
        href={ADSTERRA_CINEMA_UNITS.secondarySmartlinkUrl}
        target="_blank"
        rel="noopener noreferrer nofollow"
        data-testid="cinema-smartlink-vip-backup"
        className="inline-flex items-center justify-center gap-2 rounded-2xl border border-emerald-400/50 bg-emerald-500/15 px-4 py-3 text-xs font-black text-emerald-300 shadow-lg shadow-emerald-500/10 transition hover:scale-[1.02] hover:border-emerald-400 hover:text-white sm:text-sm"
      >
        <span>🚀</span>
        <span>سيرفر بديل HD مباشر ↗</span>
      </a>
    </div>
  );
}

/** High-CTR Mid-Match Adsterra Smartlink strip replacing the dead 300x250 banner above tabs */
export function MidMatchDirectLinkStrip() {
  return (
    <div
      data-testid="cinema-mid-directlink-strip"
      className="my-3 flex flex-wrap items-center justify-between gap-2.5 rounded-2xl border border-amber-400/35 bg-gradient-to-r from-slate-900 via-slate-900/95 to-amber-950/30 px-4 py-3 shadow-sm"
    >
      <div className="flex items-center gap-2 text-xs font-extrabold text-slate-100">
        <span>🔥</span>
        <span>روابط البث السريع والملخصات الفورية (بدون تقطيع)</span>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <a
          href={ADSTERRA_CINEMA_UNITS.smartlinkUrl}
          target="_blank"
          rel="noopener noreferrer nofollow"
          data-testid="cinema-mid-primary-link"
          className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-black text-slate-950 shadow transition hover:bg-amber-300"
        >
          <span>⚡ سيرفر المشاهدة السريع</span>
        </a>
        <a
          href={ADSTERRA_CINEMA_UNITS.secondarySmartlinkUrl}
          target="_blank"
          rel="noopener noreferrer nofollow"
          data-testid="cinema-mid-adsterra-link"
          className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-400/50 bg-emerald-500/15 px-3.5 py-2 text-xs font-black text-emerald-300 transition hover:bg-emerald-500/25 hover:text-white"
        >
          <span>📊 مركز الإحصائيات والنتائج</span>
        </a>
      </div>
    </div>
  );
}

/** Soft, dismissible top bar for Facebook / Instagram In-App Browser visitors */
export function FacebookInAppBrowserBar({
  userAgent = typeof navigator !== "undefined" ? navigator.userAgent || "" : "",
  currentUrl = typeof window !== "undefined" ? window.location.href : "",
} = {}) {
  const isFbIab = isFacebookInAppBrowser(userAgent);
  const isAndroid = ANDROID_RE.test(userAgent);
  const [dismissed, setDismissed] = useState(() => {
    try {
      return typeof window !== "undefined" && window.sessionStorage.getItem("kora_fb_iab_dismissed") === "1";
    } catch {
      return false;
    }
  });

  if (!isFbIab || dismissed) return null;

  const intentUrl = isAndroid ? buildAndroidChromeIntentUrl(currentUrl) : "";

  function handleDismiss() {
    setDismissed(true);
    try {
      window.sessionStorage.setItem("kora_fb_iab_dismissed", "1");
    } catch {}
  }

  return (
    <div
      data-testid="fb-iab-bar"
      className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-amber-400/40 bg-gradient-to-r from-slate-900 via-[#121528] to-amber-950/30 px-3.5 py-2.5 text-xs shadow-md"
    >
      <div className="flex items-center gap-2 font-bold text-slate-100">
        <span>⚡</span>
        {isAndroid ? (
          <span>لبث HD بدون تقطيع وتشغيل ملء الشاشة</span>
        ) : (
          <span>لبث HD بدون تقطيع: اضغط ⋯ بالأعلى ثم «فتح في المتصفح»</span>
        )}
      </div>
      <div className="flex items-center gap-2">
        {isAndroid && intentUrl ? (
          <a
            href={intentUrl}
            data-testid="fb-iab-open-chrome"
            className="inline-flex items-center gap-1 rounded-xl bg-amber-400 px-3 py-1.5 text-xs font-black text-slate-950 shadow transition hover:bg-amber-300"
          >
            <span>افتح في Chrome ↗</span>
          </a>
        ) : null}
        <button
          type="button"
          onClick={handleDismiss}
          aria-label="إغلاق تنبيه المتصفح"
          data-testid="fb-iab-dismiss"
          className="flex h-6 w-6 items-center justify-center rounded-full border border-slate-600 bg-slate-900 text-xs font-bold text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          ✕
        </button>
      </div>
    </div>
  );
}

/** Lightweight, 3-signal OR, dismissible Anti-AdBlock prompt (skips FB IAB) */
export function AntiAdblockPrompt({
  userAgent = typeof navigator !== "undefined" ? navigator.userAgent || "" : "",
  checkDelayMs = 1500,
  enableNetworkProbe = true,
} = {}) {
  const isFbIab = isFacebookInAppBrowser(userAgent);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (isFbIab || typeof window === "undefined" || typeof document === "undefined") return undefined;
    try {
      if (window.sessionStorage.getItem("kora_anti_adblock_dismissed") === "1") return undefined;
    } catch {}

    let cancelled = false;
    const refBait = document.createElement("div");
    refBait.setAttribute("aria-hidden", "true");
    refBait.style.cssText = "position:absolute;left:-9999px;top:-9999px;width:10px;height:10px;";

    const bait = document.createElement("div");
    bait.className = "adsbox pub_300x250 ad-banner";
    bait.setAttribute("aria-hidden", "true");
    bait.style.cssText = "position:absolute;left:-9999px;top:-9999px;width:10px;height:10px;";

    document.body.appendChild(refBait);
    document.body.appendChild(bait);

    function reveal() {
      if (!cancelled) setVisible(true);
    }

    const timer = window.setTimeout(() => {
      try {
        const style = window.getComputedStyle ? window.getComputedStyle(bait) : null;
        const cosmeticBlocked =
          (refBait.offsetHeight > 0 && bait.offsetHeight === 0) ||
          (style && (style.display === "none" || style.visibility === "hidden"));
        const scriptBlocked = Boolean(window.__adsterraBlocked);
        if (cosmeticBlocked || scriptBlocked) {
          reveal();
        }
      } catch {}
    }, checkDelayMs);

    if (
      enableNetworkProbe &&
      typeof window.fetch === "function" &&
      (typeof navigator === "undefined" || navigator.onLine !== false)
    ) {
      Promise.resolve(
        window.fetch("https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js", {
          method: "HEAD",
          mode: "no-cors",
          cache: "no-store",
        }),
      ).catch(() => {
        if (typeof navigator === "undefined" || navigator.onLine !== false) {
          reveal();
        }
      });
    }

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      if (refBait.parentNode) refBait.parentNode.removeChild(refBait);
      if (bait.parentNode) bait.parentNode.removeChild(bait);
    };
  }, [isFbIab, checkDelayMs, enableNetworkProbe]);

  if (!visible || isFbIab) return null;

  function handleContinue() {
    setVisible(false);
    try {
      window.sessionStorage.setItem("kora_anti_adblock_dismissed", "1");
    } catch {}
  }

  return (
    <div
      data-testid="anti-adblock-prompt"
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-md rounded-2xl border border-amber-400/40 bg-[#121528] p-6 text-center shadow-2xl">
        <div className="mb-2 text-2xl">🛡️</div>
        <h2 className="mb-2 text-base font-black text-white">مانع الإعلانات مفعّل</h2>
        <p className="mb-5 text-xs leading-6 text-slate-300">
          البث المباشر مجاني بدعم الإعلانات الخفيفة. أوقف مانع الإعلانات لضمان عمل السيرفرات.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2.5">
          <button
            type="button"
            onClick={() => window.location.reload()}
            data-testid="anti-adblock-reload"
            className="rounded-xl bg-amber-400 px-4 py-2 text-xs font-black text-slate-950 transition hover:bg-amber-300"
          >
            تم الإيقاف — إعادة التحميل
          </button>
          <button
            type="button"
            onClick={handleContinue}
            data-testid="anti-adblock-continue"
            className="rounded-xl border border-slate-600 bg-slate-800/80 px-4 py-2 text-xs font-bold text-slate-200 transition hover:bg-slate-700"
          >
            متابعة
          </button>
        </div>
      </div>
    </div>
  );
}
