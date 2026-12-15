import { useState } from "react";
import { Button, TextInput } from "../../ui";

interface QuickChatBoxProps {
  /**
   * Hands one draft to the shell. `false` means the frame was not sent (for
   * example the socket is down) and the draft stays in the input.
   */
  onSend: (message: string) => boolean;
  disabled?: boolean;
  /** Shell-owned feedback: pending send, server rejection, ... */
  notice?: QuickChatNotice | null;
}

export interface QuickChatNotice {
  tone: "info" | "error";
  text: string;
}

/**
 * Right pane (bottom): free-chat input (F-023 AC-4).
 * Labeled input + submit button; Enter sends. Sends on a dead socket go
 * through the hook's no-throw send (F-025-BR-2).
 *
 * H-06: the server has no chat handler and answers the inbound frame with
 * `session.error` / `unsupported_event`, so a submit must not silently clear
 * the draft as if it were delivered. The text stays in the box until chat has
 * a real acknowledgement, and the outcome is shown inline.
 */
export function QuickChatBox({ onSend, disabled = false, notice = null }: QuickChatBoxProps) {
  const [value, setValue] = useState("");
  const [localNotice, setLocalNotice] = useState<QuickChatNotice | null>(null);

  const submit = () => {
    const trimmed = value.trim();
    if (trimmed === "") return;
    const accepted = onSend(trimmed);
    if (accepted === false) {
      setLocalNotice({
        tone: "error",
        text: "Chưa gửi được tin nhắn: máy chủ chưa sẵn sàng. Nội dung vẫn được giữ trong ô nhập.",
      });
      return;
    }
    setLocalNotice(null);
    // Keep the draft: `chat.message` has no positive acknowledgement yet, so
    // clearing would imply delivery the server never confirmed.
  };

  const shown = localNotice ?? notice;

  return (
    <div className="ui-chat" style={{ flexDirection: "column", alignItems: "stretch" }}>
      <form
        aria-label="Quick Chat"
        className="ui-row"
        style={{ alignItems: "center", width: "100%" }}
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <TextInput
          value={value}
          disabled={disabled}
          fill
          onChange={(e) => {
            setValue(e.target.value);
            if (localNotice) setLocalNotice(null);
          }}
          placeholder="Nhắn cho agent..."
          aria-label="Tin nhắn nhanh cho agent"
        />
        <Button type="submit" variant="primary" disabled={disabled || value.trim() === ""}>
          Gửi
        </Button>
      </form>
      {shown ? (
        <p
          className={shown.tone === "error" ? "ui-note ui-note--danger" : "ui-note"}
          role={shown.tone === "error" ? "alert" : "status"}
        >
          {shown.text}
        </p>
      ) : null}
    </div>
  );
}
