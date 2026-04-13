import { Layout, Typography } from "antd";
import { tokens } from "../../theme";

const { Footer } = Layout;
const { Text, Link } = Typography;

const footerStyle = {
  textAlign: "center" as const,
  borderTop: `1px solid ${tokens.colorBorderLight}`,
  padding: "16px 32px",
  background: tokens.colorBgSurface,
};

export default function AppFooter() {
  return (
    <Footer style={footerStyle}>
      <Text type="secondary" style={{ fontSize: 14 }}>
        Powered by AirNxt |{" "}
        <Link
          href="https://airnxt.ai"
          target="_blank"
          style={{ color: tokens.colorTextMuted, fontSize: 14 }}
        >
          airnxt.ai
        </Link>
      </Text>
    </Footer>
  );
}
