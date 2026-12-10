import { useState } from "react";
import { Button, TextInput } from "../../ui";

interface QuickChatBoxProps {
  onSend: (message: string) => void;
  disabled?: boolean;
}

/**
 * Right pane (bottom): free-chat input (F-023 AC-4).
 * Labeled input + submit button; Enter sends. Sends on a dead socket go
 * through the hook's no-throw send (F-025-BR-2).
 */
export function QuickChatBox({ onSend, disabled = false }: QuickChatBoxProps) {
  const [value, setValue] = useState("");

  const submit = () => {
    const trimmed = value.trim();
    if (trimmed === "") return;
    onSend(trimmed);
    setValue("");
  };

  return (
    <form
      aria-label="Quick Chat"
      className="ui-chat"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <TextInput
        value={value}
        disabled={disabled}
        fill
        onChange={(e) => setValue(e.target.value)}
        placeholder="Nhắn cho agent..."
        aria-label="Tin nhắn nhanh cho agent"
      />
      <Button type="submit" variant="primary" disabled={disabled || value.trim() === ""}>
        Gửi
      </Button>
    </form>
  );
}
