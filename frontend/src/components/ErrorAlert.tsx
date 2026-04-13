import { Alert, Button } from "antd";

interface Props {
  message: string;
  onDismiss: () => void;
}

export default function ErrorAlert({ message, onDismiss }: Props) {
  return (
    <Alert
      type="error"
      showIcon
      message="Check Failed"
      description={message}
      action={
        <Button size="small" danger onClick={onDismiss}>
          Dismiss
        </Button>
      }
      style={{ marginBottom: 24, borderRadius: 8 }}
    />
  );
}
