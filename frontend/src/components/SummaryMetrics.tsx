import { Card, Col, Row, Statistic } from "antd";
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  ExclamationCircleOutlined,
} from "@ant-design/icons";
import type { MSNResult, Verdict } from "../types/adCheck";

interface Props {
  results: MSNResult[];
}

export default function SummaryMetrics({ results }: Props) {
  const counts: Record<Verdict, number> = {
    APPLICABLE: 0,
    NOT_APPLICABLE: 0,
    INCONCLUSIVE: 0,
  };
  for (const r of results) {
    counts[r.verdict]++;
  }

  return (
    <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
      <Col xs={24} sm={8}>
        <Card
          style={{
            background: "#f6ffed",
            borderRadius: 10,
            border: "1px solid #b7eb8f",
          }}
        >
          <Statistic
            title="Applicable"
            value={counts.APPLICABLE}
            valueStyle={{ color: "#52c41a", fontSize: 32, fontWeight: 700 }}
            prefix={<CheckCircleOutlined />}
          />
        </Card>
      </Col>
      <Col xs={24} sm={8}>
        <Card
          style={{
            background: "#fff2f0",
            borderRadius: 10,
            border: "1px solid #ffccc7",
          }}
        >
          <Statistic
            title="Not Applicable"
            value={counts.NOT_APPLICABLE}
            valueStyle={{ color: "#ff4d4f", fontSize: 32, fontWeight: 700 }}
            prefix={<CloseCircleOutlined />}
          />
        </Card>
      </Col>
      <Col xs={24} sm={8}>
        <Card
          style={{
            background: "#fffbe6",
            borderRadius: 10,
            border: "1px solid #ffe58f",
          }}
        >
          <Statistic
            title="Inconclusive"
            value={counts.INCONCLUSIVE}
            valueStyle={{ color: "#faad14", fontSize: 32, fontWeight: 700 }}
            prefix={<ExclamationCircleOutlined />}
          />
        </Card>
      </Col>
    </Row>
  );
}
