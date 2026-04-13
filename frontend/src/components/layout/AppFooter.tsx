import { Layout, Typography } from "antd";

const { Footer } = Layout;
const { Text, Link } = Typography;

export default function AppFooter() {
  return (
    <Footer
      style={{
        textAlign: "center",
        borderTop: "1px solid #e8ecf1",
        padding: "16px 32px",
        background: "#ffffff",
      }}
    >
      <Text type="secondary" style={{ fontSize: 13 }}>
        Powered by AirNxt |{" "}
        <Link
          href="https://airnxt.ai"
          target="_blank"
          style={{ color: "#8c8c8c", fontSize: 13 }}
        >
          airnxt.ai
        </Link>
      </Text>
    </Footer>
  );
}
