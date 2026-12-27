import { Download, Menu, Settings } from "lucide-react";

interface HeaderProps {
  hasConversation: boolean;
  onOpenSidebar: () => void;
  onExportText: () => void;
  onExportJson: () => void;
  onSettings: () => void;
}

export function Header({
  hasConversation,
  onOpenSidebar,
  onExportText,
  onExportJson,
  onSettings,
}: HeaderProps) {
  return (
    <header className="app-header">
      <div className="header-leading">
        <button
          className="icon-button mobile-menu"
          onClick={onOpenSidebar}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>
        <div>
          <strong>Campus AI</strong>
          <span>Your personal campus assistant</span>
        </div>
      </div>
      <div className="header-actions">
        {hasConversation && (
          <>
            <button
              className="icon-button"
              onClick={onExportText}
              aria-label="Export conversation as text"
              title="Export text"
            >
              <Download size={18} />
            </button>
            <button
              className="header-text-button"
              onClick={onExportJson}
            >
              JSON
            </button>
          </>
        )}
        <button
          className="icon-button"
          onClick={onSettings}
          aria-label="Open settings"
        >
          <Settings size={18} />
        </button>
      </div>
    </header>
  );
}
