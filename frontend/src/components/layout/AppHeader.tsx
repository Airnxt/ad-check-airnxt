import { Layout, Tag } from "antd";
import { tokens } from "../../theme";

const { Header } = Layout;

const headerStyle = {
  display: "flex",
  alignItems: "center",
  gap: 14,
  padding: "0 32px",
  borderBottom: `1px solid ${tokens.colorBorderLight}`,
  background: tokens.colorBgSurface,
  position: "sticky" as const,
  top: 0,
  zIndex: 100,
};

export default function AppHeader() {
  return (
    <Header style={headerStyle}>
      <img src="/logo-color.svg" alt="AirNxt" style={{ height: 34 }} />
      <div
        style={{
          width: 1,
          height: 28,
          background: tokens.colorBorderMedium,
          margin: "0 2px",
        }}
      />
      <span
        style={{
          fontSize: 17,
          fontWeight: 600,
          color: tokens.colorBrand,
          letterSpacing: "-0.01em",
        }}
      >
        AD Check
      </span>
      <Tag color="blue" style={{ marginLeft: 4, fontSize: 11, lineHeight: "18px", padding: "0 6px" }}>
        Beta
      </Tag>
    </Header>
  );
}
