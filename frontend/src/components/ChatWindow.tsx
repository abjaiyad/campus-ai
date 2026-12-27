import { ArrowDown } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { ChatMessage as ChatMessageType } from "../types";
import { ChatMessage } from "./ChatMessage";
import { TypingIndicator } from "./TypingIndicator";

interface ChatWindowProps {
  messages: ChatMessageType[];
  loading: boolean;
  diagnostics: boolean;
  onRetry: () => void;
}

export function ChatWindow({
  messages,
  loading,
  diagnostics,
  onRetry,
}: ChatWindowProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const nearBottomRef = useRef(true);
  const [showLatest, setShowLatest] = useState(false);

  const scrollToLatest = () => {
    const element = scrollRef.current;
    if (element) {
      element.scrollTo({
        top: element.scrollHeight,
        behavior: "smooth",
      });
      nearBottomRef.current = true;
      setShowLatest(false);
    }
  };

  useEffect(() => {
    if (nearBottomRef.current) {
      window.requestAnimationFrame(scrollToLatest);
    }
  }, [messages.length, loading]);

  const handleScroll = () => {
    const element = scrollRef.current;
    if (!element) return;
    const nearBottom =
      element.scrollHeight - element.scrollTop - element.clientHeight < 90;
    nearBottomRef.current = nearBottom;
    setShowLatest(!nearBottom);
  };

  return (
    <div
      className="chat-scroll"
      ref={scrollRef}
      onScroll={handleScroll}
      aria-live="polite"
    >
      <div className="message-list">
        {messages.map((message) => (
          <ChatMessage
            key={message.id}
            message={message}
            diagnostics={diagnostics}
            onRetry={onRetry}
          />
        ))}
        {loading && (
          <div className="assistant-loading">
            <div className="assistant-avatar" aria-hidden="true">
              <span>AI</span>
            </div>
            <TypingIndicator />
          </div>
        )}
      </div>
      {showLatest && (
        <button
          className="scroll-latest"
          onClick={scrollToLatest}
          aria-label="Scroll to latest message"
        >
          <ArrowDown size={16} />
          Latest
        </button>
      )}
    </div>
  );
}
