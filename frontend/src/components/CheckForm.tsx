import { useState } from "react";
import { Button, Card, Form, Input, message, Upload, Typography } from "antd";
import { InboxOutlined, SearchOutlined } from "@ant-design/icons";
import type { RcFile, UploadFile } from "antd/es/upload";
import { tokens } from "../theme";

const { Dragger } = Upload;
const MAX_FILE_SIZE_MB = 50;

interface CheckFormProps {
  onSubmit: (params: {
    pdf: File;
    aircraftType: string;
    msns: string;
    provider: string;
  }) => void;
  isLoading: boolean;
  checksRemaining: number;
}

export default function CheckForm({ onSubmit, isLoading, checksRemaining }: CheckFormProps) {
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [aircraftType, setAircraftType] = useState("");
  const [msns, setMsns] = useState("");
  const [msnError, setMsnError] = useState<string | null>(null);

  const validateMsns = (value: string): boolean => {
    if (!value.trim()) {
      setMsnError(null);
      return false;
    }
    const tokens = value
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    for (const t of tokens) {
      if (!/^\d+$/.test(t)) {
        setMsnError(`"${t}" is not a valid integer MSN.`);
        return false;
      }
    }
    setMsnError(null);
    return tokens.length > 0;
  };

  const handleMsnChange = (value: string) => {
    setMsns(value);
    validateMsns(value);
  };

  const isReady =
    fileList.length > 0 &&
    aircraftType.trim().length > 0 &&
    msns.trim().length > 0 &&
    !msnError &&
    checksRemaining > 0;

  const handleSubmit = () => {
    const file = fileList[0]?.originFileObj;
    if (!file) return;
    onSubmit({
      pdf: file,
      aircraftType: aircraftType.trim(),
      msns: msns.trim(),
      provider: "auto",
    });
  };

  return (
    <Card style={{ boxShadow: tokens.shadow, marginBottom: 32 }}>
      <Form layout="vertical">
        <Form.Item
          label={
            <Typography.Text strong>
              Airworthiness Directive (PDF)
            </Typography.Text>
          }
          required
        >
          <Dragger
            accept=".pdf"
            maxCount={1}
            fileList={fileList}
            beforeUpload={(file: RcFile) => {
              if (file.size > MAX_FILE_SIZE_MB * 1024 * 1024) {
                message.error(`File is too large (${(file.size / (1024*1024)).toFixed(1)} MB). Maximum is ${MAX_FILE_SIZE_MB} MB.`);
                return Upload.LIST_IGNORE;
              }
              return false;
            }}
            onChange={(info) => setFileList(info.fileList)}
            aria-label="Upload EASA Airworthiness Directive PDF"
          >
            <p className="ant-upload-drag-icon">
              <InboxOutlined
                style={{ color: tokens.colorBrand, fontSize: 40 }}
              />
            </p>
            <p className="ant-upload-text">Click or drag an AD PDF here</p>
            <p className="ant-upload-hint">
              EASA AD documents only &middot; Max 50 MB
            </p>
          </Dragger>
        </Form.Item>

        <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
          <Form.Item
            label={
              <Typography.Text strong>Aircraft Type</Typography.Text>
            }
            required
            style={{ flex: "1 1 200px" }}
          >
            <Input
              placeholder="e.g. A320-214"
              value={aircraftType}
              onChange={(e) => setAircraftType(e.target.value)}
              size="large"
            />
          </Form.Item>

          <Form.Item
            label={
              <Typography.Text strong>MSNs (comma-separated)</Typography.Text>
            }
            required
            validateStatus={msnError ? "error" : undefined}
            help={msnError}
            style={{ flex: "1 1 200px" }}
          >
            <Input
              placeholder="e.g. 1234, 5678, 9012"
              value={msns}
              onChange={(e) => handleMsnChange(e.target.value)}
              size="large"
            />
          </Form.Item>
        </div>

        {checksRemaining <= 0 && (
          <div
            style={{
              textAlign: "center",
              padding: "12px 16px",
              background: "#fffbe6",
              border: "1px solid #ffe58f",
              borderRadius: tokens.radiusSm,
              marginBottom: 8,
            }}
          >
            <Typography.Text type="warning" strong>
              Daily limit reached (10 checks). Try again tomorrow.
            </Typography.Text>
          </div>
        )}

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 4,
          }}
        >
          <Typography.Text type="secondary" style={{ fontSize: 13 }}>
            {checksRemaining > 0
              ? `${checksRemaining} check${checksRemaining === 1 ? "" : "s"} remaining today`
              : ""}
          </Typography.Text>
        </div>

        <Form.Item style={{ marginBottom: 0 }}>
          <Button
            type="primary"
            size="large"
            block
            icon={<SearchOutlined />}
            loading={isLoading}
            disabled={!isReady || isLoading}
            onClick={handleSubmit}
            style={{ height: 48, fontWeight: 600 }}
          >
            Check Applicability
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
}
