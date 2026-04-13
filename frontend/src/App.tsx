import { Layout, Spin, Typography } from "antd";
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

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <AppHeader />
      <Content
        style={{
          maxWidth: 960,
          width: "100%",
          margin: "0 auto",
          padding: "32px 24px 48px",
        }}
      >
        <div style={{ marginBottom: 32 }}>
          <Typography.Title
            level={2}
            style={{ marginBottom: 4, color: "#0157d9" }}
          >
            AD Applicability Check
          </Typography.Title>
          <Typography.Text type="secondary" style={{ fontSize: 15 }}>
            Upload an EASA Airworthiness Directive PDF and check whether it
            applies to your fleet of aircraft by MSN.
          </Typography.Text>
        </div>

        <CheckForm onSubmit={handleSubmit} isLoading={isLoading} />

        {state.status === "error" && (
          <ErrorAlert
            message={state.message}
            onDismiss={() => dispatch({ type: "RESET" })}
          />
        )}

        {isLoading && (
          <div style={{ textAlign: "center", padding: "64px 0" }}>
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
              OCR and LLM extraction may take 30–60 seconds for large documents.
            </Typography.Text>
          </div>
        )}

        {state.status === "success" && <ResultsSection data={state.data} />}
      </Content>
      <AppFooter />
    </Layout>
  );
}
