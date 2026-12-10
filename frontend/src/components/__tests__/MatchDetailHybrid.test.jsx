import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as api from "../../lib/api";
import MatchDetailHybrid from "../MatchDetailHybrid";
import { TopResponsiveBanner, StickyMobileBanner } from "../AdsterraCinemaAds";
import { detailFixture, upcomingMatch } from "../../test/fixtures";

describe("MatchDetailHybrid", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.spyOn(window, "open").mockImplementation(() => null);
    vi.spyOn(api, "fetchActiveAds").mockResolvedValue({ ads: [] });
  });

  it("renders the score header, broadcast metadata, stream player, and summary timeline", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    expect(screen.getByTestId("detail-score")).toHaveTextContent("2");
    expect(screen.getByTestId("detail-score")).toHaveTextContent("1");
    expect(screen.getByTestId("detail-live-badge")).toHaveTextContent("مباشر الآن");
    expect(screen.getByTestId("detail-live-badge")).toHaveTextContent("68'");

    expect(screen.getAllByText("ريال مدريد").length).toBeGreaterThan(0);
    expect(screen.getAllByText("برشلونة").length).toBeGreaterThan(0);
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://live.example/embed/1",
    );
    expect(screen.getAllByText(/الدوري الإسباني/).length).toBeGreaterThan(0);

    expect(screen.getByTestId("timeline")).toHaveTextContent("Kylian Mbappe");
    expect(screen.getByTestId("timeline")).toHaveTextContent("هدف افتتاحي لريال مدريد");
  });

  it("switches to the tactical pitch with Latin names and formations", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    fireEvent.click(screen.getByTestId("tab-lineup"));

    expect(screen.getByTestId("tab-lineup")).toHaveAttribute("aria-selected", "true");
    expect(screen.getByTestId("tactical-pitch")).toBeInTheDocument();
    expect(screen.getAllByTestId("home-player")).toHaveLength(11);
    expect(screen.getAllByTestId("away-player")).toHaveLength(11);
    expect(screen.getByText("Thibaut Courtois")).toBeInTheDocument();
    expect(screen.getAllByText("Robert Lewandowski").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByTestId("home-formation")).toHaveTextContent("4-3-3");
    expect(screen.getByTestId("away-formation")).toHaveTextContent("4-3-3");
  });

  it("renders comparative stats with Arabic labels and values", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    fireEvent.click(screen.getByTestId("tab-stats"));

    const panel = screen.getByTestId("stats-panel");
    expect(panel).toHaveTextContent("الاستحواذ");
    expect(panel).toHaveTextContent("58%");
    expect(panel).toHaveTextContent("42%");
    expect(panel).toHaveTextContent("التسديدات");
    expect(panel).toHaveTextContent("14");
    expect(panel).toHaveTextContent("9");
  });

  it("renders the standings table and highlights the match teams", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    fireEvent.click(screen.getByTestId("tab-standings"));

    const table = screen.getByTestId("standings-table");
    expect(within(table).getByText("ريال مدريد")).toBeInTheDocument();
    expect(within(table).getByText("برشلونة")).toBeInTheDocument();
    expect(within(table).getByText("31")).toBeInTheDocument();
    expect(within(table).getByText("(المضيف)")).toBeInTheDocument();
  });

  it("shows kickoff time and countdown for an upcoming match", () => {
    const scheduled = {
      ...detailFixture,
      match: { ...upcomingMatch, countdown_seconds: 11720 },
      servers: [],
      events: [],
    };

    render(<MatchDetailHybrid detail={scheduled} onBack={vi.fn()} />);

    expect(screen.getAllByText("21:00").length).toBeGreaterThan(0);
    expect(screen.getByText(/تبدأ بعد/)).toHaveTextContent("03:15:20");
    expect(screen.getByTestId("stream-empty")).toBeInTheDocument();
  });

  it("invokes the back handler", () => {
    const onBack = vi.fn();
    render(<MatchDetailHybrid detail={detailFixture} onBack={onBack} />);

    fireEvent.click(screen.getByTestId("back-button"));
    expect(onBack).toHaveBeenCalledTimes(1);
  });

  it("does not render dead ad slots within match detail stream cinema", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);
    expect(screen.queryByTestId("ad-slot-sticky_bottom")).not.toBeInTheDocument();
    expect(screen.queryByTestId("ad-slot-header_top")).not.toBeInTheDocument();
  });

  it("switches stream channels via the live channel zap bar and resets to match default", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    const zapBar = screen.getByTestId("channel-zap-bar");
    expect(zapBar).toBeInTheDocument();
    expect(screen.queryByTestId("channel-zap-reset")).not.toBeInTheDocument();

    const bein2Btn = screen.getByTestId("zap-channel-bein-sports-hd-2");
    fireEvent.click(bein2Btn);

    expect(bein2Btn).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://27.shootinggames1.com/albaplayer/bein-sports-hd-2/",
    );

    const starzBtn = screen.getByTestId("zap-channel-starzplay-1");
    fireEvent.click(starzBtn);
    expect(starzBtn).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://27.shootinggames1.com/albaplayer/starzplay-1/",
    );

    fireEvent.click(screen.getByTestId("channel-zap-reset"));
    expect(screen.queryByTestId("channel-zap-reset")).not.toBeInTheDocument();
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://live.example/embed/1",
    );
  });

  it("renders the social share bar with encoded match title links", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    const shareBar = screen.getByTestId("social-share-bar");
    expect(shareBar).toBeInTheDocument();

    const wa = screen.getByTestId("share-btn-whatsapp");
    const tg = screen.getByTestId("share-btn-telegram");
    const fb = screen.getByTestId("share-btn-facebook");
    const x = screen.getByTestId("share-btn-x");

    expect(wa).toHaveAttribute("href", expect.stringContaining("api.whatsapp.com/send"));
    expect(tg).toHaveAttribute("href", expect.stringContaining("t.me/share/url"));
    expect(fb).toHaveAttribute("href", expect.stringContaining("facebook.com/sharer"));
    expect(x).toHaveAttribute("href", expect.stringContaining("twitter.com/intent/tweet"));
    expect(wa).toHaveAttribute("target", "_blank");
    expect(wa).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("synthesizes live fallback stream servers when a live match has empty static servers", () => {
    const liveWithEmptyServers = {
      ...detailFixture,
      match: {
        ...detailFixture.match,
        status: "IN_PLAY",
        channel: "beIN CONNECT",
      },
      servers: [],
    };

    render(<MatchDetailHybrid detail={liveWithEmptyServers} onBack={vi.fn()} />);

    expect(screen.queryByTestId("stream-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://27.shootinggames1.com/albaplayer/bein-sports-xtra-1/",
    );
  });

  it("does not disguise bein-sports-hd-1 under unmapped channel names like AD SPORTS Premium 1", () => {
    const adSportsWithEmptyServers = {
      ...detailFixture,
      match: {
        ...detailFixture.match,
        status: "IN_PLAY",
        channel: "AD SPORTS Premium 1",
      },
      servers: [],
    };

    render(<MatchDetailHybrid detail={adSportsWithEmptyServers} onBack={vi.fn()} />);

    expect(screen.getByTestId("stream-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("stream-iframe")).not.toBeInTheDocument();
  });

  it("renders all restored Adsterra banners, NativeBannerSlot, and 100% Adsterra Smartlink VIP actions", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    expect(screen.getByTestId("cinema-pre-player-banner")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-native-banner")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-rect-300x250")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-bottom-banner")).toBeInTheDocument();
    expect(screen.queryByTestId("cinema-sticky-mobile")).not.toBeInTheDocument();

    expect(screen.getByTestId("cinema-smartlink-vip")).toHaveAttribute(
      "href",
      "https://budgetezy.org/4/650d3c460151fee926ac4c54a92c2f8a",
    );
    expect(screen.getByTestId("cinema-smartlink-vip-backup")).toHaveAttribute(
      "href",
      "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e",
    );
    expect(screen.getByTestId("server-vip-link")).toHaveAttribute(
      "href",
      "https://budgetezy.org/4/650d3c460151fee926ac4c54a92c2f8a",
    );
    expect(screen.getByTestId("server-backup-smartlink")).toHaveAttribute(
      "href",
      "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e",
    );
    expect(screen.getByTestId("cinema-mid-directlink-strip")).toBeInTheDocument();
  });

  it("shows live badge automatically once kickoff_time_utc passes for a SCHEDULED match", () => {
    const fiveMinAgoIso = new Date(Date.now() - 5 * 60 * 1000).toISOString();
    const kickedOffMatch = {
      ...detailFixture,
      match: {
        ...upcomingMatch,
        status: "SCHEDULED",
        status_label_ar: "لم تبدأ",
        kickoff_time_utc: fiveMinAgoIso,
        countdown_seconds: 0,
      },
      servers: [],
      events: [],
    };
    render(<MatchDetailHybrid detail={kickedOffMatch} onBack={vi.fn()} />);

    expect(screen.getByTestId("detail-live-badge")).toHaveTextContent("مباشر الآن");
    expect(screen.queryByText("لم تبدأ")).not.toBeInTheDocument();
  });

  it("renders detail-score in RTL flex order with home score on the right and away score on the left", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);
    expect(screen.getByTestId("detail-score")).toHaveAttribute("dir", "rtl");
    expect(screen.getByTestId("detail-score-home")).toHaveTextContent("2");
    expect(screen.getByTestId("detail-score-away")).toHaveTextContent("1");
  });

  it("renders above-the-fold goals summary strip when match has goal events", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);
    const strip = screen.getByTestId("goals-summary-strip");
    expect(strip).toBeInTheDocument();
    expect(strip).toHaveTextContent("Kylian Mbappe");
    expect(strip).toHaveTextContent("Robert Lewandowski");
  });

  it("mounts 1 responsive leaderboard iframe on desktop and mounts TopResponsiveBanner + StickyMobileBanner on mobile", () => {
    const prevWidth = window.innerWidth;
    window.innerWidth = 1280;
    try {
      const { container, unmount } = render(
        <>
          <TopResponsiveBanner />
          <StickyMobileBanner />
        </>,
      );
      expect(container.querySelectorAll("iframe")).toHaveLength(1);
      expect(screen.getByTestId("cinema-top-leaderboard")).toBeInTheDocument();
      expect(screen.queryByTestId("cinema-sticky-mobile")).not.toBeInTheDocument();
      unmount();

      window.innerWidth = 390;
      const mobile = render(
        <>
          <TopResponsiveBanner />
          <StickyMobileBanner />
        </>,
      );
      expect(screen.getByTestId("cinema-top-leaderboard")).toBeInTheDocument();
      expect(screen.getByTestId("cinema-sticky-mobile")).toBeInTheDocument();
      expect(mobile.container.querySelectorAll("iframe")).toHaveLength(2);
    } finally {
      window.innerWidth = prevWidth;
    }
  });

  it("renders playable YouTube iframe for embeddable official highlights and preview card for beIN SPORTS", () => {
    const withHighlights = {
      ...detailFixture,
      match: {
        ...detailFixture.match,
        highlight_embed_url: "https://www.youtube.com/embed/mci123",
        highlight_videos: [
          {
            video_id: "mci123",
            title: "HIGHLIGHTS | Barcelona 2-1 Man City",
            channel_name: "Manchester City",
            channel_handle: "@mancity",
            embeddable: true,
            embed_url: "https://www.youtube.com/embed/mci123",
            watch_url: "https://www.youtube.com/watch?v=mci123",
            thumbnail_url: "https://i.ytimg.com/vi/mci123/hqdefault.jpg",
          },
          {
            video_id: "bein123",
            title: "أهداف وملخص برشلونة ومانشستر سيتي",
            channel_name: "beIN SPORTS",
            channel_handle: "@beINSPORTS",
            embeddable: false,
            embed_url: null,
            watch_url: "https://www.youtube.com/watch?v=bein123",
            thumbnail_url: "https://i.ytimg.com/vi/bein123/hqdefault.jpg",
          },
        ],
      },
    };

    render(<MatchDetailHybrid detail={withHighlights} onBack={vi.fn()} />);

    const iframe = screen.getByTestId("official-highlight-iframe");
    expect(iframe).toHaveAttribute("src", "https://www.youtube.com/embed/mci123");

    const cards = screen.getAllByTestId("official-highlight-card");
    expect(cards).toHaveLength(1);
    expect(cards[0]).toHaveAttribute("href", "https://www.youtube.com/watch?v=bein123");
    expect(cards[0]).toHaveTextContent("beIN SPORTS");
  });

  it("renders only clickable preview card and zero YouTube iframe when highlight is non-embeddable", () => {
    const beinOnly = {
      ...detailFixture,
      match: {
        ...detailFixture.match,
        highlight_embed_url: null,
        highlight_videos: [
          {
            video_id: "bein999",
            title: "ملخص أرسنال وريال مدريد",
            channel_name: "beIN SPORTS",
            channel_handle: "@beINSPORTS",
            embeddable: false,
            embed_url: null,
            watch_url: "https://www.youtube.com/watch?v=bein999",
            thumbnail_url: "https://i.ytimg.com/vi/bein999/hqdefault.jpg",
          },
        ],
      },
    };

    render(<MatchDetailHybrid detail={beinOnly} onBack={vi.fn()} />);

    expect(screen.queryByTestId("official-highlight-iframe")).not.toBeInTheDocument();
    const card = screen.getByTestId("official-highlight-card");
    expect(card).toHaveAttribute("href", "https://www.youtube.com/watch?v=bein999");
  });
});
