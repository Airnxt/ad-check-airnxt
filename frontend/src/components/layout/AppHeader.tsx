import { Layout, Tag } from "antd";

const { Header } = Layout;

export default function AppHeader() {
  return (
    <Header
      style={{
        display: "flex",
        alignItems: "center",
        gap: 14,
        padding: "0 32px",
        borderBottom: "1px solid #e8ecf1",
        background: "#ffffff",
        position: "sticky",
        top: 0,
        zIndex: 100,
      }}
    >
      <img
        src="/logo-color.svg"
        alt="AirNxt"
        style={{ height: 34 }}
      />
      <div
        style={{
          width: 1,
          height: 28,
          background: "#d9dfe8",
          margin: "0 2px",
        }}
      />
      <span
        style={{
          fontSize: 17,
          fontWeight: 600,
          color: "#0157d9",
          letterSpacing: "-0.01em",
        }}
      >
        AD Check
      </span>
      <Tag
        color="blue"
        style={{
          marginLeft: 4,
          fontSize: 11,
          lineHeight: "18px",
          padding: "0 6px",
          borderRadius: 4,
        }}
      >
        Beta
      </Tag>
    </Header>
  );
}
