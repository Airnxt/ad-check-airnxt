import { Divider, Tag, Typography } from "antd";
import { CheckCircleOutlined, ThunderboltOutlined } from "@ant-design/icons";
import type { CheckResponse } from "../types/adCheck";
import SupersessionAlert from "./SupersessionAlert";
import AdMetadataCard from "./AdMetadataCard";
import ResultsTable from "./ResultsTable";
import SummaryMetrics from "./SummaryMetrics";
import { tokens } from "../theme";

interface Props {
  data: CheckResponse;
}

export default function ResultsSection({ data }: Props) {
  return (
    <div>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          marginBottom: 20,
        }}
      >
        <CheckCircleOutlined
          style={{ color: tokens.colorBrand, fontSize: 22 }}
        />
        <Typography.Title level={4} style={{ margin: 0 }}>
          Analysis Complete
        </Typography.Title>
        {data.cache_hit && (
          <Tag
            icon={<ThunderboltOutlined />}
            color="blue"
            style={{ marginLeft: 4 }}
          >
            Cached
          </Tag>
        )}
      </div>

      {data.ad.supersedes.length > 0 && (
        <SupersessionAlert supersedes={data.ad.supersedes} />
      )}

      <SummaryMetrics results={data.results} />

      <div style={{ marginTop: 24 }}>
        <AdMetadataCard ad={data.ad} />
      </div>

      <Divider />

      <ResultsTable results={data.results} />
    </div>
  );
}
