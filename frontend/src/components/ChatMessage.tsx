import { Copy, GraduationCap, RotateCcw } from "lucide-react";
import { useState } from "react";
import type { ChatMessage as ChatMessageType } from "../types";

interface ChatMessageProps {
  message: ChatMessageType;
  diagnostics: boolean;
  onRetry: () => void;
}

async function copyText(text: string): Promise<void> {
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const textarea = document.createElement("textarea");
  textarea.value = text;
  document.body.appendChild(textarea);
  textarea.select();
  document.execCommand("copy");
  textarea.remove();
}

export function ChatMessage({
  message,
  diagnostics,
  onRetry,
}: ChatMessageProps) {
  const [copied, setCopied] = useState(false);
  const isAssistant = message.role === "assistant";

  const handleCopy = async () => {
    try {
      await copyText(message.content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
      setCopied(false);
    }
  };

  return (
    <article
      className={`chat-message ${isAssistant ? "assistant" : "user"}`}
      aria-label={`${isAssistant ? "Campus AI" : "You"} message`}
    >
      {isAssistant && (
        <div className="assistant-avatar" aria-hidden="true">
          <GraduationCap size={18} />
        </div>
      )}
      <div className="message-column">
        <div className="message-bubble">{message.content}</div>
        {isAssistant && (
          <div className="message-actions">
            <button onClick={handleCopy} aria-label="Copy response">
              <Copy size={14} />
              {copied ? "Copied" : "Copy"}
            </button>
            {message.decisionType === "fallback" && (
              <button onClick={onRetry} aria-label="Retry response">
                <RotateCcw size={14} />
                Retry
              </button>
            )}
          </div>
        )}
        {diagnostics && isAssistant && (
          <div className="diagnostics">
            Intent: {message.intent ?? "none"} · Decision:{" "}
            {message.decisionType ?? "unknown"} · Score:{" "}
            {message.confidenceScore?.toFixed(3) ?? "n/a"} · Response:{" "}
            {message.responseTimeMs?.toFixed(1) ?? "n/a"} ms
          </div>
        )}
      </div>
    </article>
  );
}
