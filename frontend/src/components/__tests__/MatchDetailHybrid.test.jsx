import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as api from "../../lib/api";
import MatchDetailHybrid from "../MatchDetailHybrid";
import { TopResponsiveBanner, StickyMobileBanner } from "../AdsterraCinemaAds";
import { detailFixture, upcomingMatch } from "../../test/fixtures";

describe("MatchDetailHybrid", () => {
  beforeEach(() => {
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
      "https://26.shootinggames1.com/albaplayer/bein-sports-hd-2/",
    );

    const starzBtn = screen.getByTestId("zap-channel-starzplay-1");
    fireEvent.click(starzBtn);
    expect(starzBtn).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("stream-iframe")).toHaveAttribute(
      "src",
      "https://26.shootinggames1.com/albaplayer/starzplay-1/",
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
      "https://26.shootinggames1.com/albaplayer/bein-sports-xtra-1/",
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

  it("renders expanded Adsterra cinema placements and backup VIP smartlinks", () => {
    render(<MatchDetailHybrid detail={detailFixture} onBack={vi.fn()} />);

    expect(screen.getByTestId("cinema-pre-player-banner")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-smartlink-vip")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-smartlink-vip-backup")).toHaveAttribute(
      "href",
      "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e",
    );
    expect(screen.getByTestId("server-backup-smartlink")).toHaveAttribute(
      "href",
      "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e",
    );
    expect(screen.getByTestId("cinema-native-banner")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-rect-300x250")).toBeInTheDocument();
    expect(screen.getByTestId("cinema-bottom-banner")).toBeInTheDocument();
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

  it("mounts only the single active viewport banner on desktop and omits hidden mobile banners", () => {
    const prevWidth = window.innerWidth;
    window.innerWidth = 1280;
    try {
      const { container } = render(
        <>
          <TopResponsiveBanner />
          <StickyMobileBanner />
        </>,
      );
      expect(container.querySelectorAll("iframe")).toHaveLength(1);
      expect(screen.queryByTestId("cinema-sticky-mobile")).not.toBeInTheDocument();
    } finally {
      window.innerWidth = prevWidth;
    }
  });
});
