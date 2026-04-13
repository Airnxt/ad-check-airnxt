import { Col, Layout, Row, Spin, Typography } from "antd";
import { LoadingOutlined } from "@ant-design/icons";
import { useReducer } from "react";
import AppHeader from "./components/layout/AppHeader";
import AppFooter from "./components/layout/AppFooter";
import CheckForm from "./components/CheckForm";
import ResultsSection from "./components/ResultsSection";
import ErrorAlert from "./components/ErrorAlert";
import type { CheckResponse } from "./types/adCheck";
import { runAdCheck } from "./api/adCheck";

import "./App.css";

const { Content } = Layout;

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

export default function App() {
  const [state, dispatch] = useReducer(reducer, { status: "idle" });

  const handleSubmit = async (params: {
    pdf: File;
    aircraftType: string;
    msns: string;
    provider: string;
  }) => {
    dispatch({ type: "SUBMIT" });
    try {
      const data = await runAdCheck(params);
      dispatch({ type: "SUCCESS", payload: data });
    } catch (err) {
      dispatch({
        type: "ERROR",
        message:
          err instanceof Error ? err.message : "An unknown error occurred.",
      });
    }
  };

  const isLoading = state.status === "loading";
  const hasResults = state.status === "success" || state.status === "error" || isLoading;

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <AppHeader />
      <Content style={{ padding: "32px 32px 48px" }}>
        <Row gutter={32} style={{ maxWidth: 1400, margin: "0 auto" }}>
          {/* Left column: Form (sticky) */}
          <Col xs={24} lg={hasResults ? 8 : 12} xl={hasResults ? 7 : 10} style={{ transition: "all 0.3s ease" }}>
            <div className="form-column">
              <div style={{ marginBottom: 24 }}>
                <Typography.Title
                  level={3}
                  style={{ marginBottom: 4, color: "#0157d9" }}
                >
                  AD Applicability Check
                </Typography.Title>
                <Typography.Text type="secondary" style={{ fontSize: 14 }}>
                  Upload an EASA AD PDF and check whether it applies to your
                  fleet by MSN.
                </Typography.Text>
              </div>

              <CheckForm onSubmit={handleSubmit} isLoading={isLoading} />
            </div>
          </Col>

          {/* Right column: Results */}
          {hasResults && (
            <Col xs={24} lg={16} xl={17}>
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
                        style={{ fontSize: 48, color: "#0157d9" }}
                        spin
                      />
                    }
                  />
                  <Typography.Paragraph
                    type="secondary"
                    style={{ marginTop: 20, fontSize: 15 }}
                  >
                    Analysing AD document...
                  </Typography.Paragraph>
                  <Typography.Text type="secondary" style={{ fontSize: 13 }}>
                    OCR and LLM extraction may take 30–60 seconds for large
                    documents.
                  </Typography.Text>
                </div>
              )}

              {state.status === "success" && (
                <ResultsSection data={state.data} />
              )}
            </Col>
          )}

          {/* Idle state: centered hint */}
          {!hasResults && (
            <Col xs={24} lg={12} xl={14}>
              <div className="idle-panel">
                <div className="idle-icon">&#9992;</div>
                <Typography.Title level={4} type="secondary" style={{ marginBottom: 8 }}>
                  Ready to check
                </Typography.Title>
                <Typography.Text type="secondary">
                  Upload an AD PDF, enter your aircraft type and MSNs, then hit
                  Check Applicability. Results will appear here.
                </Typography.Text>
              </div>
            </Col>
          )}
        </Row>
      </Content>
      <AppFooter />
    </Layout>
  );
}
