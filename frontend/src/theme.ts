import type { ThemeConfig } from "antd";

/* ── Design tokens ─────────────────────────────────────────────────── */

export const tokens = {
  colorBrand: "#0157d9",
  colorBrandHover: "#0040a8",
  colorBrandActive: "#003080",
  colorBorderLight: "#e8ecf1",
  colorBorderMedium: "#d9dfe8",
  colorBgSubtle: "#f7f9fc",
  colorBgMuted: "#fafbfd",
  colorBgSurface: "#ffffff",
  colorTextMuted: "#8c8c8c",
  shadow: "0 1px 4px rgba(0,0,0,0.06)",
  headerHeight: 64,
  radiusSm: 6,
  radiusLg: 8,
} as const;

/* ── Ant Design theme config ───────────────────────────────────────── */

export const airnxtTheme: ThemeConfig = {
  token: {
    colorPrimary: tokens.colorBrand,
    colorLink: tokens.colorBrand,
    colorLinkHover: tokens.colorBrandHover,
    borderRadius: tokens.radiusSm,
    borderRadiusLG: tokens.radiusLg,
    fontFamily:
      "'DM Sans', 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    fontSize: 16,
  },
  components: {
    Button: {
      colorPrimaryHover: tokens.colorBrandHover,
      colorPrimaryActive: tokens.colorBrandActive,
    },
    Table: {
      headerBg: "#f0f5ff",
      rowHoverBg: "#f5f8ff",
    },
    Upload: {
      colorFillAlter: "#f0f5ff",
    },
    Layout: {
      headerBg: tokens.colorBgSurface,
      headerHeight: tokens.headerHeight,
      bodyBg: tokens.colorBgSubtle,
      footerBg: tokens.colorBgSurface,
    },
  },
};

/* ── Verdict config ────────────────────────────────────────────────── */
/* APPLICABLE = action required (red/warning) — the AD applies to your aircraft.
   NOT_APPLICABLE = all clear (green) — your aircraft is unaffected.
   INCONCLUSIVE = needs manual review (amber). */

export const verdictConfig = {
  APPLICABLE: {
    tagColor: "error" as const,
    rowBg: "#fff2f0",
    rowBgHover: "#ffe8e6",
    cardBg: "#fff2f0",
    cardBorder: "#ffccc7",
    progressColor: "#ff4d4f",
    statColor: "#cf1322",
    label: "APPLICABLE",
  },
  NOT_APPLICABLE: {
    tagColor: "success" as const,
    rowBg: "#f6ffed",
    rowBgHover: "#e8f5e0",
    cardBg: "#f6ffed",
    cardBorder: "#b7eb8f",
    progressColor: "#52c41a",
    statColor: "#389e0d",
    label: "NOT APPLICABLE",
  },
  INCONCLUSIVE: {
    tagColor: "warning" as const,
    rowBg: "#fffbe6",
    rowBgHover: "#fff3c4",
    cardBg: "#fffbe6",
    cardBorder: "#ffe58f",
    progressColor: "#faad14",
    statColor: "#946200",
    label: "INCONCLUSIVE",
  },
} as const;
