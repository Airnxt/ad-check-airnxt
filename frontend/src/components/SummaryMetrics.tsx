import { Card, Col, Row, Statistic } from "antd";
import {
  WarningOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
} from "@ant-design/icons";
import type { MSNResult, Verdict } from "../types/adCheck";
import { verdictConfig } from "../theme";

interface Props {
  results: MSNResult[];
}

const statStyle = { fontSize: 32, fontWeight: 700 } as const;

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
            background: verdictConfig.APPLICABLE.cardBg,
            border: `1px solid ${verdictConfig.APPLICABLE.cardBorder}`,
          }}
        >
          <Statistic
            title="Applicable"
            value={counts.APPLICABLE}
            valueStyle={{ ...statStyle, color: verdictConfig.APPLICABLE.statColor }}
            prefix={<WarningOutlined />}
          />
        </Card>
      </Col>
      <Col xs={24} sm={8}>
        <Card
          style={{
            background: verdictConfig.NOT_APPLICABLE.cardBg,
            border: `1px solid ${verdictConfig.NOT_APPLICABLE.cardBorder}`,
          }}
        >
          <Statistic
            title="Not Applicable"
            value={counts.NOT_APPLICABLE}
            valueStyle={{ ...statStyle, color: verdictConfig.NOT_APPLICABLE.statColor }}
            prefix={<CheckCircleOutlined />}
          />
        </Card>
      </Col>
      <Col xs={24} sm={8}>
        <Card
          style={{
            background: verdictConfig.INCONCLUSIVE.cardBg,
            border: `1px solid ${verdictConfig.INCONCLUSIVE.cardBorder}`,
          }}
        >
          <Statistic
            title="Inconclusive"
            value={counts.INCONCLUSIVE}
            valueStyle={{ ...statStyle, color: verdictConfig.INCONCLUSIVE.statColor }}
            prefix={<ExclamationCircleOutlined />}
          />
        </Card>
      </Col>
    </Row>
  );
}
