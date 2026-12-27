import { AlertCircle, Send } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { isHostedDemo } from "../runtime";

interface ChatInputProps {
  loading: boolean;
  disabled: boolean;
  error: string | null;
  onSend: (message: string) => Promise<boolean>;
  onRetry: () => void;
}

export function ChatInput({
  loading,
  disabled,
  error,
  onSend,
  onRetry,
}: ChatInputProps) {
  const [draft, setDraft] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const composingRef = useRef(false);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }, [draft]);

  const submit = async () => {
    const message = draft.trim();
    if (!message || loading || submitting || disabled) return;
    setSubmitting(true);
    const success = await onSend(message);
    if (success) setDraft("");
    setSubmitting(false);
  };

  const handleKeyDown = (
    event: KeyboardEvent<HTMLTextAreaElement>,
  ) => {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !composingRef.current
    ) {
      event.preventDefault();
      void submit();
    }
  };

  return (
    <div className="composer">
      {error && (
        <div className="composer-error" role="alert">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button onClick={onRetry}>Try again</button>
        </div>
      )}
      <div className="chat-input-shell">
        <textarea
          ref={textareaRef}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={handleKeyDown}
          onCompositionStart={() => {
            composingRef.current = true;
          }}
          onCompositionEnd={() => {
            composingRef.current = false;
          }}
          placeholder="Ask anything about college..."
          aria-label="Ask Campus AI"
          maxLength={2000}
          rows={1}
          disabled={disabled}
        />
        <button
          className="send-button"
          onClick={() => void submit()}
          disabled={
            disabled ||
            loading ||
            submitting ||
            draft.trim().length === 0
          }
          aria-label="Send message"
        >
          <Send size={19} />
        </button>
      </div>
      <p className="composer-disclaimer">
        {isHostedDemo
          ? "Public demo: fictional data. Questions go to the hosted server. Do not enter personal information."
          : "Campus AI uses local demo information. Verify important details."}
      </p>
    </div>
  );
}
