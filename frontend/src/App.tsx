import { Button, Col, Layout, Row, Spin, Typography } from "antd";
import { FileSearchOutlined, LoadingOutlined } from "@ant-design/icons";
import { useReducer, useRef, useEffect, useState } from "react";
import AppHeader from "./components/layout/AppHeader";
import AppFooter from "./components/layout/AppFooter";
import CheckForm from "./components/CheckForm";
import ResultsSection from "./components/ResultsSection";
import ErrorAlert from "./components/ErrorAlert";
import GatePage from "./components/GatePage";
import type { CheckResponse } from "./types/adCheck";
import { runAdCheck } from "./api/adCheck";
import { getUserStatus, type RegisterResponse } from "./api/register";
import { tokens } from "./theme";

import "./App.css";

const { Content } = Layout;

type AuthState =
  | { phase: "checking" }
  | { phase: "gate" }
  | { phase: "authenticated"; token: string; checksRemaining: number };

type AppState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: CheckResponse }
  | { status: "error"; message: string };

type Action =
  | { type: "SUBMIT" }
  | { type: "SUCCESS"; payload: CheckResponse }
  | { type: "ERROR"; message: string }
  | { type: "RESET" };

function reducer(_state: AppState, action: Action): AppState {
  switch (action.type) {
    case "SUBMIT":
      return { status: "loading" };
    case "SUCCESS":
      return { status: "success", data: action.payload };
    case "ERROR":
      return { status: "error", message: action.message };
    case "RESET":
      return { status: "idle" };
  }
}

const TOKEN_KEY = "ad_check_token";
const USER_KEY = "ad_check_user";

export default function App() {
  const [auth, setAuth] = useState<AuthState>(() => {
    const token = localStorage.getItem(TOKEN_KEY);
    return token ? { phase: "checking" as const } : { phase: "gate" as const };
  });
  const [state, dispatch] = useReducer(reducer, { status: "idle" });
  const abortRef = useRef<AbortController | null>(null);

  // Validate existing token on mount
  useEffect(() => {
    if (auth.phase !== "checking") return;

    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) return;

    getUserStatus(token)
      .then((status) => {
        setAuth({
          phase: "authenticated",
          token,
          checksRemaining: status.checks_remaining,
        });
      })
      .catch(() => {
        // Token invalid or expired
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
        setAuth({ phase: "gate" });
      });
  }, [auth.phase]);

  const handleRegistered = (data: RegisterResponse) => {
    localStorage.setItem(TOKEN_KEY, data.token);
    localStorage.setItem(USER_KEY, JSON.stringify({ name: data.name, email: data.email }));
    setAuth({
      phase: "authenticated",
      token: data.token,
      checksRemaining: data.checks_remaining,
    });
  };

  const handleSubmit = async (params: {
    pdf: File;
    aircraftType: string;
    msns: string;
    provider: string;
  }) => {
    if (auth.phase !== "authenticated") return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    dispatch({ type: "SUBMIT" });
    try {
      const data = await runAdCheck(params, auth.token, controller.signal);
      dispatch({ type: "SUCCESS", payload: data });
      // Decrement remaining checks
      setAuth((prev) =>
        prev.phase === "authenticated"
          ? { ...prev, checksRemaining: Math.max(0, prev.checksRemaining - 1) }
          : prev,
      );
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        dispatch({ type: "RESET" });
        return;
      }
      dispatch({
        type: "ERROR",
        message:
          err instanceof Error ? err.message : "An unknown error occurred.",
      });
    }
  };

  const handleCancel = () => {
    abortRef.current?.abort();
    dispatch({ type: "RESET" });
  };

  // Auth checking state: show loading spinner
  if (auth.phase === "checking") {
    return (
      <Layout style={{ minHeight: "100vh" }}>
        <AppHeader />
        <Content
          style={{
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
          }}
        >
          <Spin
            indicator={
              <LoadingOutlined
                style={{ fontSize: 48, color: tokens.colorBrand }}
                spin
              />
            }
          />
        </Content>
      </Layout>
    );
  }

  // Gate page: not authenticated
  if (auth.phase === "gate") {
    return <GatePage onRegistered={handleRegistered} />;
  }

  // Authenticated: show the tool
  const isLoading = state.status === "loading";
  const hasResults =
    state.status === "success" || state.status === "error" || isLoading;

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <AppHeader />
      <Content className="app-content">
        <main aria-label="AD Applicability Check">
          <Row gutter={32} style={{ maxWidth: 1400, margin: "0 auto" }}>
            {/* Left column: Form (sticky) */}
            <Col
              xs={24}
              lg={hasResults ? 8 : 12}
              xl={hasResults ? 7 : 10}
              style={{ transition: "all 0.3s ease" }}
            >
              <div className="form-column">
                <div style={{ marginBottom: 24 }}>
                  <Typography.Title
                    level={3}
                    style={{ marginBottom: 4, color: tokens.colorBrand }}
                  >
                    AD Applicability Check
                  </Typography.Title>
                  <Typography.Text type="secondary">
                    Upload an EASA AD PDF and check whether it applies to your
                    fleet by MSN.
                  </Typography.Text>
                </div>

                <CheckForm
                  onSubmit={handleSubmit}
                  isLoading={isLoading}
                  checksRemaining={auth.checksRemaining}
                />
              </div>
            </Col>

            {/* Right column: Results */}
            {hasResults && (
              <Col
                xs={24}
                lg={16}
                xl={17}
                aria-live="polite"
                role="region"
                aria-label="Check results"
              >
                {state.status === "error" && (
                  <ErrorAlert
                    message={state.message}
                    onDismiss={() => dispatch({ type: "RESET" })}
                  />
                )}

                {isLoading && (
                  <div className="loading-panel">
                    <Spin
                      indicator={
                        <LoadingOutlined
                          style={{ fontSize: 48, color: tokens.colorBrand }}
                          spin
                        />
                      }
                    />
                    <Typography.Paragraph
                      type="secondary"
                      style={{ marginTop: 20 }}
                    >
                      Analysing AD document...
                    </Typography.Paragraph>
                    <Typography.Text type="secondary" style={{ fontSize: 14 }}>
                      OCR and LLM extraction may take 30-60 seconds for large
                      documents.
                    </Typography.Text>
                    <Button
                      style={{ marginTop: 20 }}
                      onClick={handleCancel}
                    >
                      Cancel
                    </Button>
                  </div>
                )}

                {state.status === "success" && (
                  <ResultsSection data={state.data} />
                )}
              </Col>
            )}

            {/* Idle state */}
            {!hasResults && (
              <Col xs={24} lg={12} xl={14}>
                <div className="idle-panel">
                  <FileSearchOutlined
                    style={{ fontSize: 48, color: "#bfbfbf" }}
                  />
                  <Typography.Title
                    level={4}
                    type="secondary"
                    style={{ marginBottom: 8, marginTop: 16 }}
                  >
                    Ready to check
                  </Typography.Title>
                  <Typography.Text type="secondary">
                    Upload an AD PDF, enter your aircraft type and MSNs, then
                    hit Check Applicability. Results will appear here.
                  </Typography.Text>
                </div>
              </Col>
            )}
          </Row>
        </main>
      </Content>
      <AppFooter />
    </Layout>
  );
}
