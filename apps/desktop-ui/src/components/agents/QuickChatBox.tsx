import { useState } from "react";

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
      style={{
        display: "flex",
        gap: 8,
        padding: 12,
        flexShrink: 0,
        borderTop: "1px solid #ddd",
      }}
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <input
        type="text"
        value={value}
        disabled={disabled}
        onChange={(e) => setValue(e.target.value)}
        placeholder="Nhắn cho agent..."
        aria-label="Tin nhắn nhanh cho agent"
        style={{
          flex: 1,
          minWidth: 0,
          padding: "6px 10px",
          boxSizing: "border-box",
        }}
      />
      <button
        type="submit"
        disabled={disabled || value.trim() === ""}
        style={{
          padding: "6px 14px",
          flexShrink: 0,
          cursor: disabled ? "not-allowed" : "pointer",
        }}
      >
        Gửi
      </button>
    </form>
  );
}