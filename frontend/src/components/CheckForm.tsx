import { useState } from "react";
import {
  Button,
  Card,
  Form,
  Input,
  Select,
  Upload,
  Typography,
} from "antd";
import {
  InboxOutlined,
  SearchOutlined,
} from "@ant-design/icons";
import type { UploadFile } from "antd";

const { Dragger } = Upload;

interface CheckFormProps {
  onSubmit: (params: {
    pdf: File;
    aircraftType: string;
    msns: string;
    provider: string;
  }) => void;
  isLoading: boolean;
}

export default function CheckForm({ onSubmit, isLoading }: CheckFormProps) {
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [aircraftType, setAircraftType] = useState("");
  const [msns, setMsns] = useState("");
  const [provider, setProvider] = useState("auto");
  const [msnError, setMsnError] = useState<string | null>(null);

  const validateMsns = (value: string): boolean => {
    if (!value.trim()) {
      setMsnError(null);
      return false;
    }
    const tokens = value.split(",").map((t) => t.trim()).filter(Boolean);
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
    !msnError;

  const handleSubmit = () => {
    const file = fileList[0]?.originFileObj;
    if (!file) return;
    onSubmit({
      pdf: file,
      aircraftType: aircraftType.trim(),
      msns: msns.trim(),
      provider,
    });
  };

  return (
    <Card
      style={{
        borderRadius: 10,
        boxShadow: "0 1px 4px rgba(0,0,0,0.06)",
        marginBottom: 32,
      }}
    >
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
            beforeUpload={() => false}
            onChange={(info) => setFileList(info.fileList)}
            style={{ borderRadius: 8 }}
          >
            <p className="ant-upload-drag-icon">
              <InboxOutlined style={{ color: "#0157d9", fontSize: 40 }} />
            </p>
            <p className="ant-upload-text" style={{ fontSize: 15 }}>
              Click or drag an AD PDF here
            </p>
            <p className="ant-upload-hint">
              EASA AD documents only &middot; Max 200 MB
            </p>
          </Dragger>
        </Form.Item>

        <div style={{ display: "flex", gap: 16 }}>
          <Form.Item
            label={
              <Typography.Text strong>Aircraft Type</Typography.Text>
            }
            required
            style={{ flex: 1 }}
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
              <Typography.Text strong>
                MSNs (comma-separated)
              </Typography.Text>
            }
            required
            validateStatus={msnError ? "error" : undefined}
            help={msnError}
            style={{ flex: 1 }}
          >
            <Input
              placeholder="e.g. 1234, 5678, 9012"
              value={msns}
              onChange={(e) => handleMsnChange(e.target.value)}
              size="large"
            />
          </Form.Item>
        </div>

        <Form.Item
          label={
            <Typography.Text strong>LLM Provider</Typography.Text>
          }
        >
          <Select
            value={provider}
            onChange={setProvider}
            size="large"
            style={{ maxWidth: 280 }}
            options={[
              { value: "auto", label: "Auto-detect" },
              { value: "openai", label: "OpenAI (GPT-4o)" },
              { value: "anthropic", label: "Anthropic (Claude)" },
            ]}
          />
        </Form.Item>

        <Form.Item style={{ marginBottom: 0, marginTop: 8 }}>
          <Button
            type="primary"
            size="large"
            block
            icon={<SearchOutlined />}
            loading={isLoading}
            disabled={!isReady || isLoading}
            onClick={handleSubmit}
            style={{
              height: 48,
              fontSize: 16,
              fontWeight: 600,
              borderRadius: 8,
            }}
          >
            Check Applicability
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
}
