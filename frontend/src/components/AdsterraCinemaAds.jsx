import { useEffect, useState } from "react";

export const MONETAG_CINEMA_DIRECT_LINK = "https://uplcm.com/4/12459750";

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
  monetagDirectLink: MONETAG_CINEMA_DIRECT_LINK,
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

/** Dead 0%-CTR display banners remain disabled for maximum RPM & speed */
export function TopResponsiveBanner() {
  return null;
}

export function DesktopSideRails() {
  return null;
}

export function MediumRectBanner() {
  return null;
}

export function PrePlayerBanner() {
  return null;
}

export function BottomTabsBanner() {
  return null;
}

/** High-CTR Native Banner directly below the stream player */
export function NativeBannerSlot() {
  useEffect(() => {
    const scriptId = `adsterra-native-${ADSTERRA_CINEMA_UNITS.nativeId}`;
    if (document.getElementById(scriptId)) return;
    const s = document.createElement("script");
    s.id = scriptId;
    s.async = true;
    s.setAttribute("data-cfasync", "false");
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
      className="fixed inset-x-0 bottom-0 z-40 flex items-center justify-center border-t border-slate-700/70 bg-slate-950/95 px-2 py-1.5 backdrop-blur md:hidden"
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

/** High-converting Monetag Direct Link + Adsterra Smartlink VIP Backup Server buttons right below the player */
export function SmartlinkVipButton() {
  return (
    <div className="my-3 flex flex-wrap items-center justify-center gap-2.5">
      <a
        href={MONETAG_CINEMA_DIRECT_LINK}
        target="_blank"
        rel="noopener noreferrer nofollow"
        data-testid="cinema-smartlink-vip"
        className="inline-flex items-center justify-center gap-2 rounded-2xl border border-amber-400/50 bg-gradient-to-r from-amber-500/20 via-emerald-500/20 to-sky-500/20 px-5 py-3 text-xs font-black text-amber-300 shadow-lg shadow-amber-500/10 transition hover:scale-[1.02] hover:border-amber-400 hover:text-white sm:text-sm"
      >
        <span>⚡</span>
        <span>تشغيل السيرفر الاحتياطي فائق السرعة (VIP 4K بدون تقطيع) ↗</span>
      </a>
      <a
        href={ADSTERRA_CINEMA_UNITS.smartlinkUrl}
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

/** High-CTR Mid-Match Direct Link & Smartlink strip replacing the dead 300x250 banner above tabs */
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
          href={MONETAG_CINEMA_DIRECT_LINK}
          target="_blank"
          rel="noopener noreferrer nofollow"
          data-testid="cinema-mid-monetag-link"
          className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-black text-slate-950 shadow transition hover:bg-amber-300"
        >
          <span>⚡ سيرفر المشاهدة السريع</span>
        </a>
        <a
          href={ADSTERRA_CINEMA_UNITS.smartlinkUrl}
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
