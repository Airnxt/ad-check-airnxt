import { Alert } from "antd";

interface Props {
  supersedes: string[];
}

export default function SupersessionAlert({ supersedes }: Props) {
  return (
    <Alert
      type="warning"
      showIcon
      closable
      message="Supersession Notice"
      description={`This AD supersedes the following ADs \u2014 ensure those are no longer being tracked separately: ${supersedes.join(", ")}`}
      style={{ marginBottom: 24, borderRadius: 8 }}
    />
  );
}
