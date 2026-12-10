import { useEffect, useState } from "react";

import { formatCountdown, isLiveStatus, liveMinuteLabel, teamInitial } from "../lib/format";
import { useCountdown } from "../lib/useCountdown";
import { fetchTodayMatches, localDateForOffset } from "../lib/api";
import StreamPlayerContainer from "./StreamPlayerContainer";
import TacticalPitchView from "./TacticalPitchView";
import {
  BottomTabsBanner,
  MediumRectBanner,
  MidMatchDirectLinkStrip,
  NativeBannerSlot,
  PrePlayerBanner,
  SmartlinkVipButton,
} from "./AdsterraCinemaAds";

const TABS = [
  { id: "summary", label: "الملخص" },
  { id: "lineup", label: "التشكيلة" },
  { id: "stats", label: "الإحصائيات" },
  { id: "standings", label: "الترتيب" },
];

const EVENT_ICONS = {
  goal: "⚽",
  yellow_card: "🟨",
  red_card: "🟥",
  substitution: "🔄",
  var: "📺",
};

const LIVE_SPORTS_CHANNELS = [
  ...Array.from({ length: 9 }, (_, i) => ({
    slug: `bein-sports-hd-${i + 1}`,
    label: `beIN HD ${i + 1}`,
  })),
  { slug: "bein-sports-xtra-1", label: "beIN XTRA 1" },
  { slug: "bein-sports-xtra-2", label: "beIN XTRA 2" },
  { slug: "starzplay-1", label: "STARZPLAY 1" },
  { slug: "starzplay-2", label: "STARZPLAY 2" },
];

function buildChannelOverrideServers(channelItem) {
  return [
    {
      id: `zap-${channelItem.slug}-1`,
      server_name: `${channelItem.label} • الرئيسي`,
      type: "iframe",
      url: `https://26.shootinggames1.com/albaplayer/${channelItem.slug}/`,
      quality: "1080p",
      is_active: true,
    },
    {
      id: `zap-${channelItem.slug}-2`,
      server_name: `${channelItem.label} • احتياطي`,
      type: "iframe",
      url: `https://25.shootinggames1.com/albaplayer/${channelItem.slug}/`,
      quality: "720p",
      is_active: true,
    },
  ];
}

function resolveFallbackChannelItem(channelName) {
  if (!channelName || typeof channelName !== "string") return null;
  const clean = channelName.trim().toLowerCase();
  if (!clean) return null;

  if (/(xtra|extra|اكسترا|إكسترا)/.test(clean)) {
    const m = clean.match(/([1-9])/);
    const num = m ? m[1] : "1";
    return { slug: `bein-sports-xtra-${num}`, label: `beIN XTRA ${num}` };
  }
  if (/(connect|كونكت)/.test(clean)) {
    return { slug: "bein-sports-xtra-1", label: "beIN XTRA 1" };
  }
  if (/(english|إنجليزية|انجليزية)/.test(clean) && clean.includes("1")) {
    return { slug: "bein-sports-english-1", label: "beIN EN 1" };
  }
  if (/(news|إخبارية|اخبارية)/.test(clean)) {
    return { slug: "bein-sports-news", label: "beIN News" };
  }
  if (/(bein|بي ان|بي إن|بين)/.test(clean)) {
    const m = clean.match(/(?:^|[^0-9])([1-9])(?:[^0-9]|$)/);
    if (m) {
      return { slug: `bein-sports-hd-${m[1]}`, label: `beIN HD ${m[1]}` };
    }
  }
  return null;
}

function resolveClientFallbackServers(match) {
  if (!match || match.status === "FINISHED" || match.status === "POSTPONED") {
    return [];
  }
  const inLiveState = isLiveStatus(match.status);
  let inWindow = inLiveState;
  if (!inWindow) {
    if (typeof match.countdown_seconds === "number") {
      inWindow = match.countdown_seconds <= 3600;
    } else if (match.kickoff_time_utc) {
      const kickoffMs = Date.parse(match.kickoff_time_utc);
      if (!Number.isNaN(kickoffMs)) {
        inWindow = Date.now() >= kickoffMs - 60 * 60 * 1000;
      }
    }
  }
  if (!inWindow) return [];

  const chItem = resolveFallbackChannelItem(match.channel);
  return chItem ? buildChannelOverrideServers(chItem) : [];
}

function ChannelZapBar({ selectedChannel, onSelectChannel, onReset, matchChannel }) {
  return (
    <section
      data-testid="channel-zap-bar"
      aria-label="قنوات البث المباشر"
      className="rounded-2xl border border-slate-800/70 bg-slate-900/95 p-3 shadow-sm"
    >
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-100">
          <span aria-hidden="true">📺</span>
          قنوات البث المباشر
        </span>

        {selectedChannel && (
          <button
            type="button"
            data-testid="channel-zap-reset"
            onClick={onReset}
            className="inline-flex items-center gap-1 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-[11px] font-bold text-emerald-300 transition hover:bg-emerald-500/25"
          >
            <span aria-hidden="true">↩</span>
            العودة لبث المباراة{matchChannel ? ` (${matchChannel})` : ""}
          </button>
        )}
      </div>

      <div className="no-scrollbar flex items-center gap-1.5 overflow-x-auto pb-0.5">
        {LIVE_SPORTS_CHANNELS.map((ch) => {
          const isActive = selectedChannel?.slug === ch.slug;
          return (
            <button
              key={ch.slug}
              type="button"
              data-testid={`zap-channel-${ch.slug}`}
              aria-pressed={isActive}
              onClick={() => onSelectChannel(ch)}
              className={[
                "shrink-0 rounded-lg border px-2.5 py-1.5 text-[11px] font-bold transition",
                isActive
                  ? "border-emerald-400/70 bg-emerald-500/20 text-emerald-200 shadow-sm"
                  : "border-slate-700/80 bg-slate-800/90 text-slate-300 hover:border-slate-500 hover:text-white",
              ].join(" ")}
            >
              {ch.label}
            </button>
          );
        })}
      </div>
    </section>
  );
}

function SocialShareBar({ match }) {
  const home = match?.home_team?.name_ar || "الفريق الأول";
  const away = match?.away_team?.name_ar || "الفريق الثاني";
  const league = match?.league_name || "بث مباشر";
  const shareTitle = `شاهد بث مباشر مباراة ${home} ضد ${away} - ${league}`;
  const shareUrl =
    typeof window !== "undefined" && window.location?.href
      ? window.location.href
      : "https://kora-stream-cinema.pages.dev/";

  const encodedUrl = encodeURIComponent(shareUrl);
  const encodedTitle = encodeURIComponent(shareTitle);
  const encodedWhatsapp = encodeURIComponent(`${shareTitle}\n${shareUrl}`);

  const links = [
    {
      id: "whatsapp",
      label: "واتساب",
      href: `https://api.whatsapp.com/send?text=${encodedWhatsapp}`,
      style: "border-emerald-500/35 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20",
    },
    {
      id: "telegram",
      label: "تيليجرام",
      href: `https://t.me/share/url?url=${encodedUrl}&text=${encodedTitle}`,
      style: "border-sky-500/35 bg-sky-500/10 text-sky-300 hover:bg-sky-500/20",
    },
    {
      id: "facebook",
      label: "فيسبوك",
      href: `https://www.facebook.com/sharer/sharer.php?u=${encodedUrl}`,
      style: "border-blue-500/35 bg-blue-500/10 text-blue-300 hover:bg-blue-500/20",
    },
    {
      id: "x",
      label: "إكس",
      href: `https://twitter.com/intent/tweet?text=${encodedTitle}&url=${encodedUrl}`,
      style: "border-slate-500/40 bg-slate-800/80 text-slate-200 hover:bg-slate-700/80",
    },
  ];

  return (
    <section
      data-testid="social-share-bar"
      aria-label="مشاركة المباراة"
      className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200/70 bg-white/80 px-3.5 py-2.5 dark:border-slate-700/60 dark:bg-slate-900/85"
    >
      <span className="text-xs font-extrabold text-slate-700 dark:text-slate-200">
        شارك رابط البث المباشر:
      </span>
      <div className="flex flex-wrap items-center gap-2">
        {links.map((item) => (
          <a
            key={item.id}
            href={item.href}
            target="_blank"
            rel="noopener noreferrer"
            data-testid={`share-btn-${item.id}`}
            className={`inline-flex items-center rounded-lg border px-3 py-1 text-[11px] font-bold transition ${item.style}`}
          >
            {item.label}
          </a>
        ))}
      </div>
    </section>
  );
}

function TeamBlock({ team }) {
  if (!team) return <div className="flex flex-1" />;
  return (
    <div className="flex flex-1 flex-col items-center gap-1.5 text-center">
      {team.logo_url ? (
        <img
          src={team.logo_url}
          alt=""
          className="h-12 w-12 rounded-full object-contain sm:h-14 sm:w-14"
          onError={(e) => {
            e.currentTarget.onerror = null;
            e.currentTarget.src = "https://cdn-icons-png.flaticon.com/512/53/53283.png";
          }}
        />
      ) : (
        <span
          aria-hidden="true"
          className="flex h-12 w-12 items-center justify-center rounded-full bg-white/10 text-lg font-extrabold text-white sm:h-14 sm:w-14"
        >
          {teamInitial(team.name_ar || team.name_en)}
        </span>
      )}
      <span className="text-xs font-bold leading-5 text-white sm:text-sm">{team.name_ar || team.name_en || "الفريق"}</span>
    </div>
  );
}

function isClientKickoffLive(match) {
  if (!match || match.status !== "SCHEDULED" || !match.kickoff_time_utc) return false;
  const kickoffMs = Date.parse(match.kickoff_time_utc);
  if (!Number.isFinite(kickoffMs)) return false;
  const elapsedMs = Date.now() - kickoffMs;
  return elapsedMs >= 0 && elapsedMs <= 150 * 60 * 1000;
}

function HeaderStatus({ match }) {
  if (!match) return null;
  const apiLive = isLiveStatus(match.status);
  const live = apiLive || isClientKickoffLive(match);
  const scheduled = match.status === "SCHEDULED" && !live;
  const seconds = useCountdown(match.countdown_seconds);

  return (
    <div className="flex flex-col items-center gap-1">
      {live ? (
        <>
          <div data-testid="detail-score" dir="rtl" className="font-latin inline-flex items-center justify-center gap-2 text-2xl font-black text-white sm:text-3xl">
            <span data-testid="detail-score-home">{match.home_score ?? 0}</span>
            <span>-</span>
            <span data-testid="detail-score-away">{match.away_score ?? 0}</span>
          </div>
          <span
            data-testid="detail-live-badge"
            className="rounded-full bg-red-500/20 px-2.5 py-0.5 text-[10px] font-bold text-red-300"
          >
            {apiLive ? (match.status_label_ar || "مباشر الآن") : "مباشر الآن"}
            {apiLive && liveMinuteLabel(match) ? ` (${liveMinuteLabel(match)})` : ""}
          </span>
        </>
      ) : scheduled ? (
        <>
          <span className="font-latin text-lg font-bold text-white sm:text-xl">
            {match.kickoff_time_local || "--:--"}
          </span>
          <span className="text-[10px] font-semibold text-slate-300">
            {match.status_label_ar || "لم تبدأ"}
            {seconds !== null && seconds > 0 ? ` (تبدأ بعد ${formatCountdown(seconds)})` : ""}
          </span>
        </>
      ) : (
        <>
          <div data-testid="detail-score" dir="rtl" className="font-latin inline-flex items-center justify-center gap-2 text-2xl font-black text-white sm:text-3xl">
            <span data-testid="detail-score-home">{match.home_score ?? 0}</span>
            <span>-</span>
            <span data-testid="detail-score-away">{match.away_score ?? 0}</span>
          </div>
          <span className="rounded-full bg-slate-700/60 px-2.5 py-0.5 text-[10px] font-bold text-slate-300">
            {match.status_label_ar || "انتهت"}
          </span>
        </>
      )}
    </div>
  );
}

function Timeline({ events = [] }) {
  if (!events.length) {
    return <p className="py-8 text-center text-sm text-slate-500 dark:text-slate-400">لا توجد أحداث مسجلة بعد</p>;
  }

  return (
    <ul data-testid="timeline" className="relative space-y-3 ps-4 text-xs sm:text-sm">
      <span aria-hidden="true" className="absolute bottom-1 top-1 start-1 w-0.5 bg-slate-200 dark:bg-slate-700" />
      {events.map((event) => (
        <li key={event.id} className="relative flex items-start gap-3">
          <span
            aria-hidden="true"
            className="relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs shadow-sm dark:bg-surface-dark-raised"
          >
            {EVENT_ICONS[event.type] || "•"}
          </span>
          <div className="flex-1">
            <div className="flex items-center gap-2">
              <span dir="ltr" className="font-latin text-[11px] font-bold text-brand sm:text-xs">
                {event.minute ? `${event.minute}'` : ""}
              </span>
              <span className="font-bold text-slate-800 dark:text-slate-100">{event.player_name}</span>
              {event.team_name_ar && <span className="text-[11px] text-slate-400">({event.team_name_ar})</span>}
            </div>
            {event.description_ar && (
              <p className="mt-0.5 text-[11px] leading-5 text-slate-500 dark:text-slate-400 sm:text-xs">
                {event.description_ar}
              </p>
            )}
          </div>
        </li>
      ))}
    </ul>
  );
}

function StatsPanel({ stats = [] }) {
  if (!stats.length) {
    return <p className="py-8 text-center text-sm text-slate-500 dark:text-slate-400">لا توجد إحصائيات متاحة</p>;
  }

  return (
    <div data-testid="stats-panel" className="space-y-4">
      {stats.map((stat) => {
        const total = Number(stat.home) + Number(stat.away);
        const homeShare = total > 0 ? (Number(stat.home) / total) * 100 : 50;
        return (
          <div key={stat.key}>
            <div className="mb-1.5 flex items-center justify-between text-xs font-bold sm:text-sm">
              <span dir="ltr" className="font-latin text-brand">
                {stat.home}
                {stat.unit}
              </span>
              <span className="text-slate-600 dark:text-slate-300">{stat.label_ar}</span>
              <span dir="ltr" className="font-latin text-slate-500 dark:text-slate-400">
                {stat.away}
                {stat.unit}
              </span>
            </div>
            <div className="flex h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-surface-dark-raised">
              <div className="h-full bg-brand" style={{ width: `${homeShare}%` }} />
              <div className="h-full flex-1 bg-slate-400 dark:bg-slate-600" />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function StandingsTable({ rows = [] }) {
  if (!rows.length) {
    return <p className="py-8 text-center text-sm text-slate-500 dark:text-slate-400">لا يوجد جدول ترتيب متاح</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table data-testid="standings-table" className="w-full min-w-[560px] text-center text-[11px] sm:text-xs">
        <thead>
          <tr className="text-slate-500 dark:text-slate-400">
            <th className="px-2 py-2 font-bold">#</th>
            <th className="px-2 py-2 text-start font-bold">الفريق</th>
            <th className="px-2 py-2 font-bold">لعب</th>
            <th className="px-2 py-2 font-bold">فاز</th>
            <th className="px-2 py-2 font-bold">تعادل</th>
            <th className="px-2 py-2 font-bold">خسر</th>
            <th className="px-2 py-2 font-bold">له</th>
            <th className="px-2 py-2 font-bold">عليه</th>
            <th className="px-2 py-2 font-bold">النقاط</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const highlighted = row.is_home || row.is_away;
            return (
              <tr
                key={`${row.position}-${row.team_name_ar}`}
                className={
                  highlighted
                    ? "border-t border-brand/20 bg-brand/10 font-bold"
                    : "border-t border-slate-200/70 dark:border-slate-700/60"
                }
              >
                <td className="px-2 py-2 font-latin">{row.position}</td>
                <td className="px-2 py-2 text-start">
                  {row.team_name_ar}
                  {row.is_home && <span className="ms-1 text-[9px] text-brand">(المضيف)</span>}
                  {row.is_away && <span className="ms-1 text-[9px] text-brand">(الضيف)</span>}
                </td>
                <td className="px-2 py-2 font-latin">{row.played}</td>
                <td className="px-2 py-2 font-latin">{row.won}</td>
                <td className="px-2 py-2 font-latin">{row.drawn}</td>
                <td className="px-2 py-2 font-latin">{row.lost}</td>
                <td className="px-2 py-2 font-latin">{row.goals_for}</td>
                <td className="px-2 py-2 font-latin">{row.goals_against}</td>
                <td className="px-2 py-2 font-latin font-extrabold text-brand">{row.points}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function calculateRegionalTimes(kickoffUtc) {
  if (!kickoffUtc) return null;
  try {
    const d = new Date(kickoffUtc);
    if (isNaN(d.getTime())) return null;
    const fmt = (tz) =>
      new Intl.DateTimeFormat("en-US", {
        timeZone: tz,
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }).format(d);

    return {
      makkah: fmt("Asia/Riyadh"),
      cairo: fmt("Africa/Cairo"),
      uae: fmt("Asia/Dubai"),
      morocco: fmt("Africa/Casablanca"),
      gmt: fmt("UTC"),
    };
  } catch (e) {
    return null;
  }
}

function MatchDescriptionCard({ match }) {
  const times = calculateRegionalTimes(match.kickoff_time_utc);
  const isLive = isLiveStatus(match.status);
  const isFin = match.status === "FINISHED";

  const home = match.home_team?.name_ar || match.home_team?.name_en || "الفريق الأول";
  const away = match.away_team?.name_ar || match.away_team?.name_en || "الفريق الثاني";
  const league = match.league?.name_ar || match.league?.name_en || "البطولة";
  const channel = match.channel || "beIN SPORTS";
  const commentator = match.commentator || "يحدد لاحقاً";
  const stadium = match.stadium || "ملعب المباراة";

  return (
    <article
      data-testid="match-description-card"
      dir="rtl"
      className="rounded-3xl border border-slate-200/70 bg-gradient-to-b from-white/90 to-slate-50/90 p-4 sm:p-5 shadow-sm dark:border-slate-800 dark:from-surface-dark dark:to-surface-dark-raised/80 space-y-4"
    >
      <div className="flex items-center gap-2 border-b border-slate-200/60 pb-3 dark:border-slate-800">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand/10 text-brand text-base font-bold">
          📋
        </span>
        <div>
          <h2 className="text-xs sm:text-sm font-extrabold text-slate-800 dark:text-slate-100">
            تفاصيل وتغطية مباراة {home} ضد {away}
          </h2>
          <p className="text-[10px] text-slate-400">
            {league} {match.league?.round ? `• ${match.league.round}` : ""}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 text-[11px] sm:grid-cols-4 sm:text-xs">
        <div className="flex items-center gap-2 rounded-xl bg-slate-100/70 p-2.5 dark:bg-surface-dark-raised/60">
          <span className="text-base">📺</span>
          <div>
            <span className="text-[10px] text-slate-400 block">القناة الناقلة</span>
            <strong className="font-bold text-slate-700 dark:text-slate-200">{channel}</strong>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-xl bg-slate-100/70 p-2.5 dark:bg-surface-dark-raised/60">
          <span className="text-base">🎙️</span>
          <div>
            <span className="text-[10px] text-slate-400 block">المعلق الصوتي</span>
            <strong className="font-bold text-slate-700 dark:text-slate-200">{commentator}</strong>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-xl bg-slate-100/70 p-2.5 dark:bg-surface-dark-raised/60">
          <span className="text-base">🏟️</span>
          <div>
            <span className="text-[10px] text-slate-400 block">الملعب</span>
            <strong className="font-bold text-slate-700 dark:text-slate-200 truncate max-w-[120px] block" title={stadium}>
              {stadium}
            </strong>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-xl bg-slate-100/70 p-2.5 dark:bg-surface-dark-raised/60">
          <span className="text-base">🏆</span>
          <div>
            <span className="text-[10px] text-slate-400 block">البطولة</span>
            <strong className="font-bold text-slate-700 dark:text-slate-200 truncate max-w-[120px] block" title={league}>
              {league}
            </strong>
          </div>
        </div>
      </div>

      {times && (
        <div className="rounded-2xl border border-brand/20 bg-brand/5 p-3 dark:bg-brand/10">
          <div className="mb-2 flex items-center justify-between text-xs font-bold text-brand">
            <span className="flex items-center gap-1.5">
              <span>⏰</span> مواعيد انطلاق المباراة حسب العواصم العربية:
            </span>
            <span className="text-[10px] text-slate-400 font-normal">توقيت 24 ساعة</span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-center sm:grid-cols-5">
            <div className="rounded-xl bg-white/70 py-1.5 px-2 dark:bg-surface-dark">
              <span className="text-[10px] text-slate-400 block">مكة المكرمة 🇸🇦</span>
              <span className="font-latin text-xs font-extrabold text-slate-800 dark:text-slate-100">{times.makkah}</span>
            </div>
            <div className="rounded-xl bg-white/70 py-1.5 px-2 dark:bg-surface-dark">
              <span className="text-[10px] text-slate-400 block">القاهرة 🇪🇬</span>
              <span className="font-latin text-xs font-extrabold text-slate-800 dark:text-slate-100">{times.cairo}</span>
            </div>
            <div className="rounded-xl bg-white/70 py-1.5 px-2 dark:bg-surface-dark">
              <span className="text-[10px] text-slate-400 block">أبوظبي 🇦🇪</span>
              <span className="font-latin text-xs font-extrabold text-slate-800 dark:text-slate-100">{times.uae}</span>
            </div>
            <div className="rounded-xl bg-white/70 py-1.5 px-2 dark:bg-surface-dark">
              <span className="text-[10px] text-slate-400 block">المغرب 🇲🇦</span>
              <span className="font-latin text-xs font-extrabold text-slate-800 dark:text-slate-100">{times.morocco}</span>
            </div>
            <div className="col-span-2 sm:col-span-1 rounded-xl bg-white/70 py-1.5 px-2 dark:bg-surface-dark">
              <span className="text-[10px] text-slate-400 block">غرينتش (UTC) 🌍</span>
              <span className="font-latin text-xs font-extrabold text-slate-800 dark:text-slate-100">{times.gmt}</span>
            </div>
          </div>
        </div>
      )}

      <div className="space-y-2 text-xs sm:text-[13px] leading-relaxed text-slate-600 dark:text-slate-300">
        {isFin ? (
          <p>
            أسدل الستار على مواجهة <strong>{home}</strong> و<strong>{away}</strong> بنتيجة نهائية (<strong>{match.home_score} - {match.away_score}</strong>) في ختام منافسات الجولة ببطولة <strong>{league}</strong>، بعد مباراة شهدت أداءً تكتيكياً حماسياً وسرعة في تناقل الكرة عبر خطوط الميدان.
          </p>
        ) : isLive ? (
          <p>
            تتواصل الآن مجريات اللقاء المثير بين <strong>{home}</strong> و<strong>{away}</strong> وسط أجواء مشحونة بالحماس على أرضية <strong>{stadium}</strong>، حيث يسعى كلا الفريقين لفرض السيطرة واستغلال الفرص السانحة لحسم النقاط الثلاث في بطولة <strong>{league}</strong>.
          </p>
        ) : (
          <p>
            يلتقي فريق <strong>{home}</strong> بنظيره <strong>{away}</strong> في قمة كروية منتظرة ضمن مواجهات <strong>{league}</strong>. يدخل <strong>{home}</strong> اللقاء متسلحاً بعاملي الأرض والجمهور على أرضية <strong>{stadium}</strong> لتحقيق الفوز، في حين يسعى <strong>{away}</strong> لتأكيد تفوقه التكتيكي واقتناص نتيجة إيجابية خارج الديار في صراع حاسم لحصد النقاط وتعزيز الترتيب.
          </p>
        )}
        <p>
          يتم نقل مجريات اللقاء عبر شبكة قنوات <strong>{channel}</strong> مع تقديم تغطية شاملة واستوديو تحليلي يضم نخبة من المحللين الرياضيين لرصد التشكيلات والخطط التكتيكية، بصوت المعلق الرياضي <strong>{commentator}</strong>.
        </p>
      </div>
    </article>
  );
}

function LiveMatchesSwitcher({ matches = [], currentMatchId, onSelectMatch }) {
  const otherMatches = matches.filter((m) => String(m.id) !== String(currentMatchId));
  if (!otherMatches.length) return null;

  return (
    <nav aria-label="التبديل بين المباريات الحية" className="space-y-1.5 rounded-2xl bg-slate-900/40 p-2.5 border border-slate-800/80">
      <div className="flex items-center justify-between px-1 text-[11px] font-bold text-slate-400">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-red-500 animate-pulse" />
          مباريات أخرى جارية ومجدولة اليوم ({otherMatches.length})
        </span>
        <span className="text-[10px] text-slate-500">اضغط للتبديل الفوري بين المباريات</span>
      </div>
      <div className="no-scrollbar flex items-center gap-2 overflow-x-auto pb-1">
        {otherMatches.map((m) => {
          const isLive = isLiveStatus(m.status);
          const homeName = m.home_team?.name_ar || m.home_team?.name_en;
          const awayName = m.away_team?.name_ar || m.away_team?.name_en;

          return (
            <button
              key={m.id}
              type="button"
              onClick={() => {
                if (onSelectMatch) {
                  onSelectMatch(m.id);
                } else if (typeof window !== "undefined") {
                  window.location.href = `/match/${m.id}`;
                }
              }}
              className="flex shrink-0 items-center gap-2 rounded-xl border border-slate-700/60 bg-slate-800/90 px-3 py-1.5 text-xs text-white shadow-sm hover:border-brand/70 hover:bg-slate-700 transition"
            >
              <div className="flex items-center gap-1.5">
                <span className="font-semibold text-slate-200">{homeName}</span>
                {isLive ? (
                  <span className="rounded bg-red-500/20 px-1 font-mono text-[11px] font-extrabold text-red-400">
                    {m.home_score ?? 0} - {m.away_score ?? 0}
                  </span>
                ) : (
                  <span className="text-[10px] text-slate-400">vs</span>
                )}
                <span className="font-semibold text-slate-200">{awayName}</span>
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-[9px] font-bold ${
                  isLive ? "bg-red-500 text-white animate-pulse" : "bg-slate-700 text-slate-300"
                }`}
              >
                {isLive ? (m.live_minute_label || "مباشر") : (m.kickoff_time_local || "اليوم")}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}

function SmartLinksToolbar({ onTabChange }) {
  const [copied, setCopied] = useState(false);

  function copyMatchLink() {
    if (typeof window !== "undefined") {
      try {
        navigator.clipboard?.writeText(window.location.href);
        setCopied(true);
        setTimeout(() => setCopied(false), 2500);
      } catch (e) {
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <a
        href="https://modaraj360.blogspot.com"
        target="_blank"
        rel="noopener noreferrer"
        data-testid="detail-blogger-link"
        className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-emerald-500/10 px-3 py-1 text-xs font-bold text-emerald-600 hover:bg-emerald-500/20 dark:text-emerald-400 transition"
      >
        <span>🌐</span>
        جدول المباريات (Blogger) ↗
      </a>

      <button
        type="button"
        onClick={() => onTabChange("standings")}
        className="inline-flex items-center gap-1.5 rounded-full border border-sky-500/40 bg-sky-500/10 px-3 py-1 text-xs font-bold text-sky-400 hover:bg-sky-500/20 transition"
      >
        <span>📊</span>
        ترتيب البطولة
      </button>

      <button
        type="button"
        onClick={() => onTabChange("lineup")}
        className="inline-flex items-center gap-1.5 rounded-full border border-purple-500/40 bg-purple-500/10 px-3 py-1 text-xs font-bold text-purple-300 hover:bg-purple-500/20 transition"
      >
        <span>⚔️</span>
        التشكيلة والتكتيك
      </button>

      <button
        type="button"
        onClick={copyMatchLink}
        className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1 text-xs font-bold text-amber-300 hover:bg-amber-500/20 transition"
      >
        <span>{copied ? "✓" : "📢"}</span>
        {copied ? "تم نسخ الرابط!" : "مشاركة البث"}
      </button>
    </div>
  );
}

function OfficialHighlightsSection({ highlightVideos = [], highlightEmbedUrl = null }) {
  const videos = Array.isArray(highlightVideos) ? highlightVideos : [];
  const playableVideo = videos.find((v) => v && v.embeddable && v.embed_url);
  const iframeSrc = playableVideo?.embed_url || (
    typeof highlightEmbedUrl === "string" && highlightEmbedUrl.includes("/embed/") && !highlightEmbedUrl.includes("listType=search")
      ? highlightEmbedUrl
      : null
  );
  const previewCards = videos.filter((v) => v && (!iframeSrc || v.embed_url !== iframeSrc));

  if (!iframeSrc && previewCards.length === 0) {
    return null;
  }

  return (
    <section
      data-testid="official-highlights-section"
      aria-label="ملخصات وأهداف رسمية"
      className="rounded-2xl border border-amber-400/25 bg-[#121528] p-4 shadow-player space-y-3"
    >
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-black text-[#f5b700] sm:text-base">
          🎬 ملخصات وأهداف المباراة الرسمية
        </h3>
        <span className="rounded-full border border-amber-400/30 bg-[#1a1f38] px-2.5 py-0.5 text-[10px] font-bold text-slate-300">
          YouTube Official
        </span>
      </div>

      {iframeSrc && (
        <div className="overflow-hidden rounded-xl border border-amber-400/20 bg-[#070812]">
          <div className="aspect-video w-full">
            <iframe
              data-testid="official-highlight-iframe"
              src={iframeSrc}
              title={playableVideo?.title || "ملخص أهداف المباراة الرسمي"}
              className="h-full w-full border-0"
              loading="lazy"
              referrerPolicy="strict-origin-when-cross-origin"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowFullScreen
            />
          </div>
        </div>
      )}

      {previewCards.length > 0 && (
        <div className="grid gap-2.5 sm:grid-cols-2">
          {previewCards.map((vid) => (
            <a
              key={vid.video_id || vid.watch_url}
              data-testid="official-highlight-card"
              href={vid.watch_url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex items-center gap-3 rounded-xl border border-amber-400/20 bg-[#1a1f38]/90 p-2.5 transition hover:border-amber-400/60 hover:bg-[#1a1f38]"
            >
              {vid.thumbnail_url && (
                <img
                  src={vid.thumbnail_url}
                  alt={vid.title || "ملخص رسمي"}
                  loading="lazy"
                  className="h-14 w-24 shrink-0 rounded-lg object-cover"
                />
              )}
              <div className="min-w-0 flex-1">
                <p className="text-[10px] font-extrabold text-[#f5b700]">
                  📺 {vid.channel_name || "YouTube"} • مشاهدة على يوتيوب
                </p>
                <p className="mt-0.5 line-clamp-2 text-xs font-bold text-slate-100 group-hover:text-white">
                  {vid.title}
                </p>
              </div>
              <span className="shrink-0 rounded-lg bg-rose-600 px-2.5 py-1 text-[11px] font-extrabold text-white">
                ▶
              </span>
            </a>
          ))}
        </div>
      )}
    </section>
  );
}

export default function MatchDetailHybrid({
  detail,
  onBack,
  onSelectMatch,
  todayMatches = [],
}) {
  const [activeTab, setActiveTab] = useState("summary");
  const [liveSlate, setLiveSlate] = useState(todayMatches);
  const [selectedChannel, setSelectedChannel] = useState(null);

  const {
    match,
    servers,
    home_lineup,
    away_lineup,
    home_formation,
    away_formation,
    events,
    stats,
    standings,
  } = detail;

  useEffect(() => {
    setSelectedChannel(null);
  }, [match.id]);

  useEffect(() => {
    if (todayMatches && todayMatches.length > 0) {
      setLiveSlate(todayMatches);
      return;
    }
    let isMounted = true;
    fetchTodayMatches({ date: localDateForOffset(0) })
      .then((res) => {
        if (isMounted && res?.matches) {
          setLiveSlate(res.matches);
        }
      })
      .catch(() => {});
    return () => {
      isMounted = false;
    };
  }, [todayMatches, match.id]);

  function handleBack() {
    if (typeof document !== "undefined" && document.referrer && document.referrer.includes("blogspot.com")) {
      window.location.href = document.referrer;
      return;
    }
    onBack();
  }

  function handleSmartTabChange(tabId) {
    setActiveTab(tabId);
    const tabsEl = document.getElementById("match-tabs-section");
    if (tabsEl) {
      tabsEl.scrollIntoView({ behavior: "smooth" });
    }
  }

  return (
    <div dir="rtl" data-testid="match-detail" className="space-y-4">
      {/* 1. Navigation & Smart Links Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={handleBack}
          data-testid="back-button"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-bold text-slate-600 transition hover:border-brand/50 hover:text-brand dark:border-slate-700 dark:bg-surface-dark dark:text-slate-300"
        >
          <span aria-hidden="true">→</span>
          العودة إلى جدول المباريات
        </button>

        <SmartLinksToolbar onTabChange={handleSmartTabChange} />
      </div>

      {/* 2. Live Matches Quick Switcher Bar */}
      <LiveMatchesSwitcher
        matches={liveSlate}
        currentMatchId={match.id}
        onSelectMatch={onSelectMatch}
      />

      {/* 3. Match Header Card (beIN/UCL 60:30:10 Broadcast Palette) */}
      <header className="overflow-hidden rounded-2xl border border-amber-400/25 bg-gradient-to-br from-[#121528] via-[#121528] to-violet-950/60 p-4 shadow-player sm:p-6">
        <p className="mb-3 text-center text-[11px] font-semibold text-[#f5b700] sm:text-xs">
          {match.league?.name_ar}
          {match.league?.round ? ` • ${match.league.round}` : ""}
        </p>
        <div className="flex items-center gap-2 sm:gap-6">
          <TeamBlock team={match.home_team} />
          <div className="shrink-0">
            <HeaderStatus match={match} />
          </div>
          <TeamBlock team={match.away_team} />
        </div>
        <p className="mt-3 text-center text-[11px] text-slate-300">
          {match.competition_subtitle}
          {match.kickoff_date_local ? ` • ${match.kickoff_time_local}` : ""}
          {match.channel ? ` • 📺 ${match.channel}` : ""}
        </p>
      </header>

      {/* Instant Goals Coverage Strip (above-the-fold on mobile) */}
      {(() => {
        const goalEvents = (events || []).filter((ev) => {
          const t = String(ev?.type || ev?.event_type || "").toLowerCase();
          return t.includes("goal") || t.includes("penalty") || t.includes("own_goal");
        });
        if (!goalEvents.length) return null;
        return (
          <section
            data-testid="goals-summary-strip"
            aria-label="ملخص أهداف المباراة"
            className="rounded-xl border border-amber-400/30 bg-[#121528]/95 px-3.5 py-2.5 shadow-sm"
          >
            <div className="mb-1.5 flex items-center justify-between">
              <span className="text-xs font-extrabold text-[#f5b700]">أهداف المباراة</span>
              <span className="text-[11px] font-bold text-rose-400">{goalEvents.length} أهداف</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {goalEvents.map((g, idx) => {
                const t = String(g?.type || g?.event_type || "").toLowerCase();
                const tag = t.includes("own") ? " (عكسي)" : t.includes("penalty") ? " (ر.ج)" : "";
                return (
                  <span
                    key={`${g.minute}-${g.player_name}-${idx}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-amber-400/25 bg-[#1a1f38] px-2.5 py-1 text-[11px] font-bold text-slate-100"
                  >
                    <span className="font-latin text-[#f5b700]">{g.minute}&apos;</span>
                    <span>{g.player_name}</span>
                    {g.assist_player && (
                      <span className="text-slate-400">({g.assist_player})</span>
                    )}
                    {tag && <span className="text-amber-300">{tag}</span>}
                  </span>
                );
              })}
            </div>
          </section>
        );
      })()}

      {match.status === "SCHEDULED" && !isClientKickoffLive(match) && (
        <div className="flex items-center justify-between rounded-2xl border border-sky-500/30 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-200">
          <div className="flex items-center gap-2">
            <span className="text-base">📺</span>
            <span className="font-bold">
              البث المباشر المخصص للمباراة سيبدأ قبل صافرة البداية بـ 30 دقيقة • يعرض المشغل حالياً تغطية القناة الناقلة
            </span>
          </div>
          <span className="hidden font-mono text-[11px] text-sky-300 sm:inline">
            {match.channel || "beIN SPORTS"}
          </span>
        </div>
      )}

      {/* 4. Quick Channel Switcher & Stream Player */}
      <ChannelZapBar
        selectedChannel={selectedChannel}
        onSelectChannel={setSelectedChannel}
        onReset={() => setSelectedChannel(null)}
        matchChannel={match.channel}
      />

      <PrePlayerBanner />
      <NativeBannerSlot />

      <StreamPlayerContainer
        servers={
          selectedChannel
            ? buildChannelOverrideServers(selectedChannel)
            : servers && servers.length > 0
              ? servers
              : resolveClientFallbackServers(match)
        }
        channel={selectedChannel ? selectedChannel.label : match.channel}
        commentator={match.commentator}
      />

      <OfficialHighlightsSection
        highlightVideos={match.highlight_videos}
        highlightEmbedUrl={match.highlight_embed_url}
      />

      {/* High-RPM Non-Intrusive Monetization Below Player */}
      <SmartlinkVipButton />

      {/* 5. Match Description, Broadcast Details & Social Share */}
      <MatchDescriptionCard match={match} />

      <SocialShareBar match={match} />

      {(match.stadium || match.referee) && (
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold text-slate-500 dark:text-slate-400">
          {match.stadium && (
            <span className="rounded-full bg-slate-100 px-3 py-1 dark:bg-surface-dark-raised">
              الملعب: {match.stadium}
            </span>
          )}
          {match.referee && (
            <span className="rounded-full bg-slate-100 px-3 py-1 dark:bg-surface-dark-raised">
              الحكم: {match.referee}
            </span>
          )}
        </div>
      )}

      <MediumRectBanner />

      <MidMatchDirectLinkStrip />

      {/* 6. Center Tabs Section */}
      <section id="match-tabs-section" className="glass-card overflow-hidden rounded-3xl">
        <div
          role="tablist"
          aria-label="مركز المباراة"
          className="no-scrollbar flex items-center gap-1 overflow-x-auto border-b border-slate-200/70 p-2 dark:border-slate-700/60"
        >
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                data-testid={`tab-${tab.id}`}
                onClick={() => setActiveTab(tab.id)}
                className={[
                  "whitespace-nowrap rounded-xl px-4 py-2 text-xs font-bold transition sm:text-sm",
                  active
                    ? "bg-brand text-white shadow-sm shadow-brand/30"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-surface-dark-raised",
                ].join(" ")}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        <div className="p-3 sm:p-4" role="tabpanel">
          {activeTab === "summary" && <Timeline events={events} />}
          {activeTab === "lineup" && (
            <TacticalPitchView
              homeLineup={home_lineup}
              awayLineup={away_lineup}
              homeTeamName={match.home_team?.name_ar}
              awayTeamName={match.away_team?.name_ar}
              homeFormation={home_formation}
              awayFormation={away_formation}
            />
          )}
          {activeTab === "stats" && <StatsPanel stats={stats} />}
          {activeTab === "standings" && <StandingsTable rows={standings} />}
        </div>
      </section>

      <BottomTabsBanner />
    </div>
  );
}
