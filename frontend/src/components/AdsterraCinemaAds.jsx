export const MONETAG_CINEMA_DIRECT_LINK = "https://uplcm.com/4/12459750";
export const SMARTLINK_GATE_CAP_MS = 10 * 60 * 1000;

const GATE_LAST_KEY = "kora_cinema_smartlink_gate_last";
const GATE_ROT_KEY = "kora_cinema_smartlink_rot";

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

export function isSmartlinkGateDue(now = Date.now()) {
  try {
    if (typeof window === "undefined" || !window.localStorage) return true;
    const raw = window.localStorage.getItem(GATE_LAST_KEY);
    if (!raw) return true;
    const last = parseInt(raw, 10);
    if (Number.isNaN(last)) return true;
    return now - last >= SMARTLINK_GATE_CAP_MS;
  } catch {
    return true;
  }
}

export function triggerDirectLinkGate(now = Date.now()) {
  if (!isSmartlinkGateDue(now)) {
    return { opened: false, url: null };
  }

  let url = MONETAG_CINEMA_DIRECT_LINK;
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      const rotRaw = parseInt(window.localStorage.getItem(GATE_ROT_KEY) || "0", 10);
      const rot = Number.isNaN(rotRaw) ? 0 : rotRaw;
      url = rot % 2 === 0 ? MONETAG_CINEMA_DIRECT_LINK : ADSTERRA_CINEMA_UNITS.smartlinkUrl;
      window.localStorage.setItem(GATE_ROT_KEY, String(rot + 1));
      window.localStorage.setItem(GATE_LAST_KEY, String(now));
    }
  } catch {
    url = MONETAG_CINEMA_DIRECT_LINK;
  }

  try {
    if (typeof window !== "undefined" && typeof window.open === "function") {
      window.open(url, "_blank", "noopener,noreferrer");
    }
  } catch {
    // Ignore popup blocker / test environment errors
  }

  return { opened: true, url };
}

/** Dead 0%-CTR display banners removed for maximum mobile RPM & speed */
export function AdsterraIframeBanner() {
  return null;
}

export function TopResponsiveBanner() {
  return null;
}

export function DesktopSideRails() {
  return null;
}

export function NativeBannerSlot() {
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

export function StickyMobileBanner() {
  return null;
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
