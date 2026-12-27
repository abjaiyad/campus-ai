import {
  BookOpen,
  GraduationCap,
  History,
  Menu,
  Moon,
  Plus,
  Settings,
  Sun,
  Trash2,
  X,
} from "lucide-react";
import type {
  Category,
  Conversation,
  ThemePreference,
} from "../types";

interface SidebarProps {
  categories: Category[];
  conversations: Conversation[];
  currentConversationId: string | null;
  mobileOpen: boolean;
  theme: ThemePreference;
  status: "healthy" | "degraded" | "unavailable" | "checking";
  onClose: () => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onRenameConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onQuestion: (question: string) => void;
  onSettings: () => void;
  onTheme: (theme: ThemePreference) => void;
}

export function Sidebar({
  categories,
  conversations,
  currentConversationId,
  mobileOpen,
  theme,
  status,
  onClose,
  onNewChat,
  onSelectConversation,
  onRenameConversation,
  onDeleteConversation,
  onQuestion,
  onSettings,
  onTheme,
}: SidebarProps) {
  const statusLabel =
    status === "healthy"
      ? "Backend online"
      : status === "degraded"
        ? "Legacy mode"
        : status === "checking"
          ? "Checking backend"
          : "Backend offline";

  return (
    <>
      <button
        className={`sidebar-overlay ${mobileOpen ? "is-open" : ""}`}
        aria-label="Close navigation"
        tabIndex={mobileOpen ? 0 : -1}
        onClick={onClose}
      />
      <aside
        className={`sidebar ${mobileOpen ? "is-open" : ""}`}
        aria-label="Campus AI navigation"
      >
        <div className="sidebar-brand">
          <div className="brand-icon" aria-hidden="true">
            <GraduationCap size={24} />
          </div>
          <div>
            <div className="brand-name">Campus AI</div>
            <div className="brand-version">V1.5</div>
          </div>
          <button
            className="icon-button sidebar-close"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <button className="new-chat-button" onClick={onNewChat}>
          <Plus size={18} />
          New chat
        </button>

        <div className="sidebar-scroll">
          <section aria-labelledby="explore-heading">
            <h2 id="explore-heading" className="sidebar-heading">
              Explore
            </h2>
            {categories.map((category) => (
              <details className="category-details" key={category.name}>
                <summary>
                  <BookOpen size={16} />
                  {category.name}
                </summary>
                <div className="category-questions">
                  {category.questions.slice(0, 4).map((question) => (
                    <button
                      key={question}
                      onClick={() => onQuestion(question)}
                    >
                      {question}
                    </button>
                  ))}
                </div>
              </details>
            ))}
          </section>

          <section aria-labelledby="recent-heading">
            <h2 id="recent-heading" className="sidebar-heading">
              <History size={15} />
              Recent
            </h2>
            {conversations.length === 0 ? (
              <p className="sidebar-empty">No saved conversations yet.</p>
            ) : (
              <div className="conversation-list">
                {[...conversations]
                  .sort((a, b) => b.updatedAt - a.updatedAt)
                  .map((conversation) => (
                    <div
                      className={`conversation-item ${
                        currentConversationId === conversation.id
                          ? "is-current"
                          : ""
                      }`}
                      key={conversation.id}
                    >
                      <button
                        className="conversation-open"
                        onClick={() =>
                          onSelectConversation(conversation.id)
                        }
                      >
                        {conversation.title}
                      </button>
                      <button
                        className="conversation-action"
                        aria-label={`Rename ${conversation.title}`}
                        onClick={() =>
                          onRenameConversation(conversation.id)
                        }
                      >
                        <Menu size={14} />
                      </button>
                      <button
                        className="conversation-action"
                        aria-label={`Delete ${conversation.title}`}
                        onClick={() =>
                          onDeleteConversation(conversation.id)
                        }
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  ))}
              </div>
            )}
          </section>
        </div>

        <div className="sidebar-footer">
          <div className={`connection-status status-${status}`}>
            <span aria-hidden="true" />
            {statusLabel}
          </div>
          <div className="theme-control" aria-label="Theme">
            <button
              className={theme === "light" ? "is-active" : ""}
              onClick={() => onTheme("light")}
              aria-label="Use light theme"
            >
              <Sun size={16} />
            </button>
            <button
              className={theme === "dark" ? "is-active" : ""}
              onClick={() => onTheme("dark")}
              aria-label="Use dark theme"
            >
              <Moon size={16} />
            </button>
          </div>
          <button className="settings-button" onClick={onSettings}>
            <Settings size={17} />
            Settings
          </button>
        </div>
      </aside>
    </>
  );
}
