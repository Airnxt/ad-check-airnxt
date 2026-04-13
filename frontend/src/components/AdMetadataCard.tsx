import { Card, Collapse, Descriptions, List, Typography } from "antd";
import type { ADExtraction } from "../types/adCheck";

interface Props {
  ad: ADExtraction;
}

export default function AdMetadataCard({ ad }: Props) {
  const collapseItems = [];

  if (ad.effectivity_conditions.length > 0) {
    collapseItems.push({
      key: "conditions",
      label: "Applicability Conditions",
      children: (
        <List
          size="small"
          dataSource={ad.effectivity_conditions}
          renderItem={(item: string) => (
            <List.Item style={{ padding: "6px 0" }}>
              <Typography.Text>{item}</Typography.Text>
            </List.Item>
          )}
        />
      ),
    });
  }

  if (ad.required_action) {
    collapseItems.push({
      key: "action",
      label: "Required Action",
      children: (
        <Typography.Paragraph style={{ marginBottom: 0 }}>
          {ad.required_action}
        </Typography.Paragraph>
      ),
    });
  }

  if (ad.notes) {
    collapseItems.push({
      key: "notes",
      label: "Notes",
      children: (
        <Typography.Paragraph style={{ marginBottom: 0 }}>
          {ad.notes}
        </Typography.Paragraph>
      ),
    });
  }

  return (
    <Card
      title="AD Metadata"
      style={{
        borderRadius: 10,
        boxShadow: "0 1px 4px rgba(0,0,0,0.06)",
      }}
    >
      <Descriptions
        column={{ xs: 1, sm: 2, md: 2 }}
        layout="vertical"
        size="small"
        items={[
          {
            key: "number",
            label: "AD Number",
            children: ad.ad_number || "\u2014",
          },
          {
            key: "title",
            label: "Title",
            children: ad.title || "\u2014",
          },
          {
            key: "tch",
            label: "Type Certificate Holder",
            children: ad.type_certificate_holder || "\u2014",
          },
          {
            key: "deadline",
            label: "Compliance Deadline",
            children: ad.compliance_deadline || "\u2014",
          },
          {
            key: "types",
            label: "Aircraft Types",
            children: ad.aircraft_types.length
              ? ad.aircraft_types.join(", ")
              : "\u2014",
          },
        ]}
      />

      {collapseItems.length > 0 && (
        <Collapse
          ghost
          items={collapseItems}
          style={{ marginTop: 12 }}
        />
      )}
    </Card>
  );
}
