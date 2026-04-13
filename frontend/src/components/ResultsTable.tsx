import { Progress, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import type { MSNResult, Verdict } from "../types/adCheck";
import { verdictConfig } from "../theme";

interface Props {
  results: MSNResult[];
}

const columns: ColumnsType<MSNResult> = [
  {
    title: "MSN",
    dataIndex: "msn",
    key: "msn",
    width: 100,
    render: (msn: number) => <strong>{msn}</strong>,
  },
  {
    title: "Verdict",
    dataIndex: "verdict",
    key: "verdict",
    width: 170,
    render: (verdict: Verdict) => (
      <Tag
        color={verdictConfig[verdict].tagColor}
        style={{ fontWeight: 600, fontSize: 13, padding: "2px 10px" }}
      >
        {verdictConfig[verdict].label}
      </Tag>
    ),
  },
  {
    title: "Confidence",
    dataIndex: "confidence",
    key: "confidence",
    width: 100,
    align: "center",
    render: (confidence: number, record: MSNResult) => (
      <Progress
        type="circle"
        size={42}
        percent={Math.round(confidence * 100)}
        strokeColor={verdictConfig[record.verdict].progressColor}
        format={(pct) => `${pct}%`}
      />
    ),
  },
  {
    title: "Reasoning",
    dataIndex: "reasoning",
    key: "reasoning",
    render: (text: string) => (
      <Typography.Text type="secondary" style={{ fontSize: 13 }}>
        {text}
      </Typography.Text>
    ),
  },
];

function rowClassName(record: MSNResult): string {
  const map: Record<Verdict, string> = {
    APPLICABLE: "verdict-row-applicable",
    NOT_APPLICABLE: "verdict-row-not-applicable",
    INCONCLUSIVE: "verdict-row-inconclusive",
  };
  return map[record.verdict];
}

export default function ResultsTable({ results }: Props) {
  return (
    <div>
      <Typography.Title level={4} style={{ marginBottom: 16 }}>
        Applicability Results
      </Typography.Title>
      <Table<MSNResult>
        dataSource={results}
        columns={columns}
        rowKey="msn"
        pagination={false}
        rowClassName={rowClassName}
        style={{
          borderRadius: 10,
          overflow: "hidden",
          boxShadow: "0 1px 4px rgba(0,0,0,0.06)",
        }}
      />
    </div>
  );
}
