import { Divider, Result } from "antd";
import { CheckCircleOutlined } from "@ant-design/icons";
import type { CheckResponse } from "../types/adCheck";
import SupersessionAlert from "./SupersessionAlert";
import AdMetadataCard from "./AdMetadataCard";
import ResultsTable from "./ResultsTable";
import SummaryMetrics from "./SummaryMetrics";

interface Props {
  data: CheckResponse;
}

export default function ResultsSection({ data }: Props) {
  return (
    <div style={{ marginTop: 8 }}>
      <Result
        icon={<CheckCircleOutlined style={{ color: "#0157d9" }} />}
        title="Analysis Complete"
        style={{ padding: "16px 0 8px" }}
      />

      {data.ad.supersedes.length > 0 && (
        <SupersessionAlert supersedes={data.ad.supersedes} />
      )}

      <AdMetadataCard ad={data.ad} />

      <Divider />

      <ResultsTable results={data.results} />

      <SummaryMetrics results={data.results} />
    </div>
  );
}
