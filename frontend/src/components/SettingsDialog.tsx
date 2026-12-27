import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import type { Preferences, ThemePreference } from "../types";

interface SettingsDialogProps {
  open: boolean;
  preferences: Preferences;
  storageAvailable: boolean;
  onClose: () => void;
  onTheme: (theme: ThemePreference) => void;
  onDiagnostics: (enabled: boolean) => void;
  onClearHistory: () => void;
}

export function SettingsDialog({
  open,
  preferences,
  storageAvailable,
  onClose,
  onTheme,
  onDiagnostics,
  onClearHistory,
}: SettingsDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const clearHistory = () => {
    if (
      window.confirm(
        "Clear all local conversation history? This cannot be undone.",
      )
    ) {
      onClearHistory();
      onClose();
    }
  };

  return (
    <dialog
      ref={dialogRef}
      className="settings-dialog"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClose={onClose}
      aria-labelledby="settings-title"
    >
      <div className="dialog-header">
        <div>
          <h2 id="settings-title">Settings</h2>
          <p>Local preferences for Campus AI.</p>
        </div>
        <button
          className="icon-button"
          onClick={onClose}
          aria-label="Close settings"
        >
          <X size={20} />
        </button>
      </div>
      <div className="settings-section">
        <h3>Theme</h3>
        <div className="theme-options">
          {(["light", "dark", "system"] as const).map((theme) => (
            <button
              key={theme}
              className={preferences.theme === theme ? "is-active" : ""}
              onClick={() => onTheme(theme)}
            >
              {theme[0].toUpperCase() + theme.slice(1)}
            </button>
          ))}
        </div>
      </div>
      <label className="toggle-row">
        <span>
          <strong>Developer diagnostics</strong>
          <small>Show intent, decision and measured response details.</small>
        </span>
        <input
          type="checkbox"
          checked={preferences.diagnostics}
          onChange={(event) => onDiagnostics(event.target.checked)}
        />
      </label>
      <div className="settings-section">
        <h3>Privacy</h3>
        <p>
          Conversation history stays in this browser. Campus AI does not use
          external AI services or analytics. Answers come from the local FAQ
          engine.
        </p>
        {!storageAvailable && (
          <p className="storage-warning" role="alert">
            Local storage is unavailable. Changes may not survive a reload.
          </p>
        )}
      </div>
      <div className="settings-section">
        <h3>Application information</h3>
        <p>Campus AI V1.5 · Engine V1.4.1 · Local FastAPI backend</p>
      </div>
      <button className="danger-button" onClick={clearHistory}>
        Clear conversation history
      </button>
    </dialog>
  );
}
