import type { ThemeConfig } from "antd";

export const airnxtTheme: ThemeConfig = {
  token: {
    colorPrimary: "#0157d9",
    colorLink: "#0157d9",
    colorLinkHover: "#0040a8",
    borderRadius: 6,
    borderRadiusLG: 8,
    fontFamily:
      "'DM Sans', 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    fontSize: 14,
  },
  components: {
    Button: {
      colorPrimaryHover: "#0040a8",
      colorPrimaryActive: "#003080",
    },
    Table: {
      headerBg: "#f0f5ff",
      rowHoverBg: "#f5f8ff",
    },
    Upload: {
      colorFillAlter: "#f0f5ff",
    },
    Layout: {
      headerBg: "#ffffff",
      headerHeight: 64,
      bodyBg: "#f7f9fc",
      footerBg: "#ffffff",
    },
  },
};

export const verdictConfig = {
  APPLICABLE: {
    tagColor: "success" as const,
    rowBg: "#f6ffed",
    progressColor: "#52c41a",
    label: "APPLICABLE",
  },
  NOT_APPLICABLE: {
    tagColor: "error" as const,
    rowBg: "#fff2f0",
    progressColor: "#ff4d4f",
    label: "NOT APPLICABLE",
  },
  INCONCLUSIVE: {
    tagColor: "warning" as const,
    rowBg: "#fffbe6",
    progressColor: "#faad14",
    label: "INCONCLUSIVE",
  },
} as const;
