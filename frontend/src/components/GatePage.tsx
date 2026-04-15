import { useState, useRef, useCallback, useEffect } from "react";
import {
  Alert,
  Button,
  Card,
  Form,
  Input,
  Layout,
  Typography,
  message,
} from "antd";
import { UserOutlined, MailOutlined, PhoneOutlined } from "@ant-design/icons";
import AppHeader from "./layout/AppHeader";
import AppFooter from "./layout/AppFooter";
import { registerUser, type RegisterResponse } from "../api/register";
import { tokens } from "../theme";

const { Content } = Layout;

const FREE_EMAIL_DOMAINS = new Set([
  "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
  "protonmail.com", "aol.com", "icloud.com", "mail.com",
  "yandex.com", "zoho.com", "gmx.com", "fastmail.com",
  "tutanota.com", "live.com", "msn.com", "proton.me",
  "yahoo.co.uk", "yahoo.fr", "hotmail.co.uk", "hotmail.fr",
  "googlemail.com", "me.com", "mac.com",
]);

const PHONE_REGEX = /^[\d\s+\-()]{7,20}$/;

interface TurnstileAPI {
  render: (container: string, options: { sitekey: string; size: string; callback: (token: string) => void }) => string;
  execute: (widgetId: string) => void;
}

function getTurnstile(): TurnstileAPI | undefined {
  return (window as unknown as { turnstile?: TurnstileAPI }).turnstile;
}

interface GatePageProps {
  onRegistered: (data: RegisterResponse) => void;
}

export default function GatePage({ onRegistered }: GatePageProps) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [emailError, setEmailError] = useState<string | null>(null);
  const [phoneError, setPhoneError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const turnstileRef = useRef<string | null>(null);
  const turnstileWidgetId = useRef<string | null>(null);

  // Initialize Turnstile widget via JS API (invisible mode)
  useEffect(() => {
    const siteKey = import.meta.env.VITE_TURNSTILE_SITE_KEY;
    if (!siteKey) return;

    const initTurnstile = () => {
      const turnstile = getTurnstile();
      if (!turnstile) return;

      turnstileWidgetId.current = turnstile.render("#turnstile-container", {
        sitekey: siteKey,
        size: "invisible",
        callback: (token: string) => {
          turnstileRef.current = token;
        },
      });
    };

    // Turnstile script may or may not be loaded yet
    if (getTurnstile()) {
      initTurnstile();
    } else {
      // Wait for the script to load
      const interval = setInterval(() => {
        if (getTurnstile()) {
          clearInterval(interval);
          initTurnstile();
        }
      }, 200);
      return () => clearInterval(interval);
    }
  }, []);

  const validateEmail = useCallback((value: string) => {
    if (!value.trim()) {
      setEmailError(null);
      return false;
    }
    const atIndex = value.indexOf("@");
    if (atIndex === -1) {
      setEmailError(null);
      return false;
    }
    const domain = value.slice(atIndex + 1).toLowerCase();
    if (FREE_EMAIL_DOMAINS.has(domain)) {
      setEmailError("Please use your professional work email address.");
      return false;
    }
    setEmailError(null);
    return true;
  }, []);

  const validatePhone = useCallback((value: string) => {
    if (!value.trim()) {
      setPhoneError(null);
      return false;
    }
    if (!PHONE_REGEX.test(value.trim())) {
      setPhoneError("Enter a valid phone number.");
      return false;
    }
    setPhoneError(null);
    return true;
  }, []);

  const isReady =
    name.trim().length > 0 &&
    email.trim().length > 0 &&
    email.includes("@") &&
    !emailError &&
    phone.trim().length > 0 &&
    !phoneError;

  const handleSubmit = async () => {
    if (!isReady || loading) return;

    setLoading(true);
    setError(null);

    try {
      // Execute Turnstile challenge if widget is available
      const turnstile = getTurnstile();
      if (turnstile && turnstileWidgetId.current) {
        turnstileRef.current = null;
        turnstile.execute(turnstileWidgetId.current);
        // Wait up to 5s for the token
        for (let i = 0; i < 50 && !turnstileRef.current; i++) {
          await new Promise((r) => setTimeout(r, 100));
        }
      }
      const turnstileToken = turnstileRef.current ?? "not-configured";
      const data = await registerUser(
        name.trim(),
        email.trim().toLowerCase(),
        phone.trim(),
        turnstileToken,
      );

      message.success(
        data.is_new
          ? `Welcome, ${data.name}!`
          : `Welcome back, ${data.name}!`,
      );
      onRegistered(data);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "An unknown error occurred.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <AppHeader />
      <Content
        style={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          padding: "40px 16px",
          background: tokens.colorBgSubtle,
        }}
      >
        <Card
          style={{
            maxWidth: 440,
            width: "100%",
            boxShadow: tokens.shadow,
            borderRadius: tokens.radiusLg,
            padding: "8px",
          }}
        >
          <div style={{ textAlign: "center", marginBottom: 28 }}>
            <Typography.Title
              level={3}
              style={{
                color: tokens.colorBrand,
                marginBottom: 4,
                fontSize: 22,
                fontWeight: 600,
              }}
            >
              Check EASA AD applicability for your fleet
            </Typography.Title>
            <Typography.Text
              type="secondary"
              style={{ fontSize: 14 }}
            >
              Free. 10 checks per day. Instant results.
            </Typography.Text>
          </div>

          {error && (
            <Alert
              type="error"
              message={error}
              closable
              onClose={() => setError(null)}
              style={{ marginBottom: 16 }}
            />
          )}

          <Form layout="vertical">
            <Form.Item
              label={<Typography.Text strong>Full Name</Typography.Text>}
              required
            >
              <Input
                prefix={<UserOutlined style={{ color: tokens.colorTextMuted }} />}
                placeholder="e.g. Sarah Chen"
                value={name}
                onChange={(e) => setName(e.target.value)}
                size="large"
                disabled={loading}
              />
            </Form.Item>

            <Form.Item
              label={
                <Typography.Text strong>Professional Email</Typography.Text>
              }
              required
              validateStatus={emailError ? "error" : undefined}
              help={emailError}
            >
              <Input
                prefix={<MailOutlined style={{ color: tokens.colorTextMuted }} />}
                placeholder="e.g. sarah@acme-aviation.com"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  validateEmail(e.target.value);
                }}
                onBlur={() => validateEmail(email)}
                size="large"
                disabled={loading}
              />
            </Form.Item>

            <Form.Item
              label={<Typography.Text strong>Phone</Typography.Text>}
              required
              validateStatus={phoneError ? "error" : undefined}
              help={phoneError}
            >
              <Input
                prefix={
                  <PhoneOutlined style={{ color: tokens.colorTextMuted }} />
                }
                placeholder="e.g. +44 20 7946 0958"
                value={phone}
                onChange={(e) => {
                  setPhone(e.target.value);
                  validatePhone(e.target.value);
                }}
                onBlur={() => validatePhone(phone)}
                size="large"
                disabled={loading}
              />
            </Form.Item>

            {/* Turnstile widget container (rendered via JS API in useEffect) */}
            <div id="turnstile-container" />

            <Form.Item style={{ marginBottom: 0, marginTop: 8 }}>
              <Button
                type="primary"
                size="large"
                block
                loading={loading}
                disabled={!isReady || loading}
                onClick={handleSubmit}
                style={{ height: 48, fontWeight: 600 }}
              >
                Get Started
              </Button>
            </Form.Item>
          </Form>

          <div style={{ textAlign: "center", marginTop: 16 }}>
            <Typography.Text
              type="secondary"
              style={{ fontSize: 12 }}
            >
              By registering, you agree to AirNxt processing your data for this
              service.
            </Typography.Text>
          </div>
        </Card>
      </Content>
      <AppFooter />
    </Layout>
  );
}
