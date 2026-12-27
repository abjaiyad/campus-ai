import { isHostedDemo } from "./runtime";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "./components/AppShell";
import { ChatInput } from "./components/ChatInput";
import { ChatWindow } from "./components/ChatWindow";
import { Header } from "./components/Header";
import { SettingsDialog } from "./components/SettingsDialog";
import { Sidebar } from "./components/Sidebar";
import { WelcomeScreen } from "./components/WelcomeScreen";
import { useAppContext } from "./context/app-context";
import { getCategories, getHealth, sendChat } from "./services/api";
import type {
  Category,
  ChatMessage,
  Conversation,
  QuickAction,
} from "./types";
import { createId, generateTitle } from "./utils/storage";

const FALLBACK_CATEGORIES: Category[] = [
  {
    name: "Admissions",
    questions: [
      "How do I apply for admission?",
      "What is the admission deadline?",
    ],
  },
  {
    name: "Courses and Fees",
    questions: [
      "Which courses are available?",
      "What are the course fees?",
    ],
  },
  {
    name: "Scholarships",
    questions: [
      "Are scholarships available?",
      "How do I apply for a scholarship?",
    ],
  },
  {
    name: "Library",
    questions: [
      "What are the library timings?",
      "How many books can I borrow?",
    ],
  },
  {
    name: "Hostel and Campus Life",
    questions: [
      "Does the college have hostels?",
      "What facilities are available on campus?",
    ],
  },
  {
    name: "Placements",
    questions: [
      "What is the placement record?",
      "Which companies visit for placements?",
    ],
  },
  {
    name: "Contact Information",
    questions: [
      "What is the college contact information?",
      "When is the college office open?",
    ],
  },
];

const FALLBACK_QUICK_ACTIONS: QuickAction[] = [
  {
    id: "admission",
    title: "Apply for admission",
    question: "How do I apply for admission?",
  },
  {
    id: "courses",
    title: "Explore courses",
    question: "Which courses are available?",
  },
  {
    id: "facilities",
    title: "Campus facilities",
    question: "What facilities are available on campus?",
  },
  {
    id: "career",
    title: "Career support",
    question: "Is placement training provided?",
  },
];

type BackendStatus = "healthy" | "degraded" | "unavailable" | "checking";

function downloadFile(filename: string, content: string, type: string) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export default function App() {
  const {
    conversations,
    preferences,
    storageAvailable,
    setConversations,
    setTheme,
    setDiagnostics,
    clearHistory,
  } = useAppContext();
  const [categories, setCategories] =
    useState<Category[]>(FALLBACK_CATEGORIES);
  const [quickActions, setQuickActions] = useState<QuickAction[]>(
    FALLBACK_QUICK_ACTIONS,
  );
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>("checking");
  const [connectionError, setConnectionError] = useState<string | null>(
    null,
  );
  const [currentConversationId, setCurrentConversationId] = useState<
    string | null
  >(null);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [failedMessage, setFailedMessage] = useState<string | null>(null);
  const currentConversationIdRef = useRef<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const requestSequenceRef = useRef(0);

  const currentConversation =
    conversations.find(
      (conversation) => conversation.id === currentConversationId,
    ) ?? null;

  const checkHealth = useCallback(async () => {
    setBackendStatus("checking");
    setConnectionError(null);
    try {
      const health = await getHealth();
      setBackendStatus(health.status);
      if (health.status === "unavailable") {
        setConnectionError(
          isHostedDemo
            ? "The hosted server is unavailable. It may be starting up; please retry in a minute."
            : "The local backend is unavailable. Make sure the FastAPI server is running.",
        );
      }
    } catch (caught) {
      setBackendStatus("unavailable");
      setConnectionError(
        caught instanceof Error
          ? caught.message
          : (isHostedDemo ? "Campus AI could not connect to the hosted server." : "Campus AI could not connect to the local backend."),
      );
    }
  }, []);

  useEffect(() => {
    void checkHealth();
    void getCategories()
      .then((data) => {
        setCategories(data.categories);
        if (data.quick_actions.length === 4) {
          setQuickActions(data.quick_actions);
        }
      })
      .catch(() => {
        setCategories(FALLBACK_CATEGORIES);
        setQuickActions(FALLBACK_QUICK_ACTIONS);
      });
  }, [checkHealth]);

  const stopCurrentRequest = useCallback(() => {
    requestSequenceRef.current += 1;
    abortControllerRef.current?.abort();
    abortControllerRef.current = null;
  }, []);

  const sendMessage = useCallback(
    async (message: string, appendUser: boolean): Promise<boolean> => {
      stopCurrentRequest();
      const requestSequence = requestSequenceRef.current;
      let conversationId = currentConversationIdRef.current;
      const now = Date.now();

      if (!conversationId) {
        conversationId = createId();
        currentConversationIdRef.current = conversationId;
        setCurrentConversationId(conversationId);
        const userMessage: ChatMessage = {
          id: createId(),
          role: "user",
          content: message,
          createdAt: now,
        };
        const conversation: Conversation = {
          id: conversationId,
          title: generateTitle(message),
          createdAt: now,
          updatedAt: now,
          messages: appendUser ? [userMessage] : [],
        };
        setConversations((current) => [conversation, ...current]);
      } else if (appendUser) {
        const userMessage: ChatMessage = {
          id: createId(),
          role: "user",
          content: message,
          createdAt: now,
        };
        setConversations((current) =>
          current.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  updatedAt: now,
                  messages: [...conversation.messages, userMessage],
                }
              : conversation,
          ),
        );
      }

      const controller = new AbortController();
      abortControllerRef.current = controller;
      setLoading(true);
      setError(null);
      setFailedMessage(null);

      try {
        const response = await sendChat(
          message,
          conversationId,
          controller.signal,
        );
        if (
          requestSequence !== requestSequenceRef.current ||
          currentConversationIdRef.current !== conversationId
        ) {
          return false;
        }
        const assistantMessage: ChatMessage = {
          id: response.message_id,
          role: "assistant",
          content: response.answer,
          createdAt: Date.now(),
          decisionType: response.decision_type,
          intent: response.intent,
          confidenceScore: response.confidence_score,
          responseTimeMs: response.response_time_ms,
        };
        setConversations((current) =>
          current.map((conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  updatedAt: Date.now(),
                  messages: [
                    ...conversation.messages,
                    assistantMessage,
                  ],
                }
              : conversation,
          ),
        );
        return true;
      } catch (caught) {
        if (
          requestSequence !== requestSequenceRef.current ||
          currentConversationIdRef.current !== conversationId
        ) {
          return false;
        }
        setFailedMessage(message);
        setError(
          caught instanceof Error
            ? caught.message
            : "Campus AI could not complete this request.",
        );
        return false;
      } finally {
        if (requestSequence === requestSequenceRef.current) {
          setLoading(false);
          abortControllerRef.current = null;
        }
      }
    },
    [setConversations, stopCurrentRequest],
  );

  const handleSend = useCallback(
    (message: string) => sendMessage(message, true),
    [sendMessage],
  );

  const handleRetry = useCallback(() => {
    const lastUserMessage =
      failedMessage ??
      currentConversation?.messages
        .filter((message) => message.role === "user")
        .at(-1)?.content;
    if (lastUserMessage) {
      void sendMessage(lastUserMessage, false);
    } else {
      void checkHealth();
    }
  }, [
    checkHealth,
    currentConversation,
    failedMessage,
    sendMessage,
  ]);

  const handleNewChat = useCallback(() => {
    stopCurrentRequest();
    currentConversationIdRef.current = null;
    setCurrentConversationId(null);
    setLoading(false);
    setError(null);
    setFailedMessage(null);
    setMobileSidebarOpen(false);
  }, [stopCurrentRequest]);

  const handleSelectConversation = useCallback(
    (id: string) => {
      stopCurrentRequest();
      currentConversationIdRef.current = id;
      setCurrentConversationId(id);
      setLoading(false);
      setError(null);
      setFailedMessage(null);
      setMobileSidebarOpen(false);
    },
    [stopCurrentRequest],
  );

  const handleRenameConversation = useCallback(
    (id: string) => {
      const conversation = conversations.find((item) => item.id === id);
      if (!conversation) return;
      const title = window.prompt(
        "Rename conversation",
        conversation.title,
      );
      if (!title?.trim()) return;
      setConversations((current) =>
        current.map((item) =>
          item.id === id
            ? { ...item, title: title.trim(), updatedAt: Date.now() }
            : item,
        ),
      );
    },
    [conversations, setConversations],
  );

  const handleDeleteConversation = useCallback(
    (id: string) => {
      const conversation = conversations.find((item) => item.id === id);
      if (
        !conversation ||
        !window.confirm(`Delete "${conversation.title}"?`)
      ) {
        return;
      }
      setConversations((current) =>
        current.filter((item) => item.id !== id),
      );
      if (currentConversationIdRef.current === id) {
        stopCurrentRequest();
        currentConversationIdRef.current = null;
        setCurrentConversationId(null);
      }
    },
    [conversations, setConversations, stopCurrentRequest],
  );

  const handleClearHistory = useCallback(() => {
    stopCurrentRequest();
    clearHistory();
    currentConversationIdRef.current = null;
    setCurrentConversationId(null);
  }, [clearHistory, stopCurrentRequest]);

  const handleExport = useCallback(
    (format: "text" | "json") => {
      if (!currentConversation) return;
      const filename = `campus-ai-${currentConversation.id}`;
      if (format === "json") {
        downloadFile(
          `${filename}.json`,
          JSON.stringify(currentConversation, null, 2),
          "application/json",
        );
      } else {
        const text = currentConversation.messages
          .map(
            (message) =>
              `${message.role === "user" ? "You" : "Campus AI"}: ${message.content}`,
          )
          .join("\n\n");
        downloadFile(`${filename}.txt`, text, "text/plain");
      }
    },
    [currentConversation],
  );

  const backendReady =
    backendStatus === "healthy" || backendStatus === "degraded";

  return (
    <>
      <AppShell
        sidebar={
          <Sidebar
            categories={categories}
            conversations={conversations}
            currentConversationId={currentConversationId}
            mobileOpen={mobileSidebarOpen}
            theme={preferences.theme}
            status={backendStatus}
            onClose={() => setMobileSidebarOpen(false)}
            onNewChat={handleNewChat}
            onSelectConversation={handleSelectConversation}
            onRenameConversation={handleRenameConversation}
            onDeleteConversation={handleDeleteConversation}
            onQuestion={handleSend}
            onSettings={() => setSettingsOpen(true)}
            onTheme={setTheme}
          />
        }
        header={
          <Header
            hasConversation={Boolean(currentConversation)}
            onOpenSidebar={() => setMobileSidebarOpen(true)}
            onExportText={() => handleExport("text")}
            onExportJson={() => handleExport("json")}
            onSettings={() => setSettingsOpen(true)}
          />
        }
        content={
          currentConversation ? (
            <ChatWindow
              messages={currentConversation.messages}
              loading={loading}
              diagnostics={preferences.diagnostics}
              onRetry={handleRetry}
            />
          ) : (
            <WelcomeScreen
              quickActions={quickActions}
              onQuestion={handleSend}
            />
          )
        }
        composer={
          <ChatInput
            key={currentConversationId ?? "welcome"}
            loading={loading}
            disabled={!backendReady}
            error={error ?? connectionError}
            onSend={handleSend}
            onRetry={handleRetry}
          />
        }
      />
      <SettingsDialog
        open={settingsOpen}
        preferences={preferences}
        storageAvailable={storageAvailable}
        onClose={() => setSettingsOpen(false)}
        onTheme={setTheme}
        onDiagnostics={setDiagnostics}
        onClearHistory={handleClearHistory}
      />
    </>
  );
}
