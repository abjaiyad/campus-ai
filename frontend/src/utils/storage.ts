import type {
  ChatMessage,
  Conversation,
  Preferences,
  ThemePreference,
} from "../types";

export const CONVERSATIONS_KEY = "campus-ai.conversations.v1";
export const PREFERENCES_KEY = "campus-ai.preferences.v1";

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

const isNumber = (value: unknown): value is number =>
  typeof value === "number" && Number.isFinite(value);

const isMessage = (value: unknown): value is ChatMessage =>
  isRecord(value) &&
  typeof value.id === "string" &&
  (value.role === "user" || value.role === "assistant") &&
  typeof value.content === "string" &&
  isNumber(value.createdAt);

const isConversation = (value: unknown): value is Conversation =>
  isRecord(value) &&
  typeof value.id === "string" &&
  typeof value.title === "string" &&
  isNumber(value.createdAt) &&
  isNumber(value.updatedAt) &&
  Array.isArray(value.messages) &&
  value.messages.every(isMessage);

export function loadConversations(): Conversation[] {
  try {
    const raw = window.localStorage.getItem(CONVERSATIONS_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed) || parsed.version !== 1) return [];
    if (!Array.isArray(parsed.conversations)) return [];
    return parsed.conversations.filter(isConversation);
  } catch {
    return [];
  }
}

export function saveConversations(conversations: Conversation[]): boolean {
  try {
    window.localStorage.setItem(
      CONVERSATIONS_KEY,
      JSON.stringify({ version: 1, conversations }),
    );
    return true;
  } catch {
    return false;
  }
}

export function loadPreferences(): Preferences {
  const defaultPreferences: Preferences = {
    theme: "system",
    diagnostics: false,
  };
  try {
    const raw = window.localStorage.getItem(PREFERENCES_KEY);
    if (!raw) return defaultPreferences;
    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed) || parsed.version !== 1) {
      return defaultPreferences;
    }
    const theme: ThemePreference =
      parsed.theme === "light" ||
      parsed.theme === "dark" ||
      parsed.theme === "system"
        ? parsed.theme
        : "system";
    return {
      theme,
      diagnostics: parsed.diagnostics === true,
    };
  } catch {
    return defaultPreferences;
  }
}

export function savePreferences(preferences: Preferences): boolean {
  try {
    window.localStorage.setItem(
      PREFERENCES_KEY,
      JSON.stringify({ version: 1, ...preferences }),
    );
    return true;
  } catch {
    return false;
  }
}

export function createId(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function generateTitle(message: string): string {
  const normalized = message.trim().replace(/\s+/g, " ");
  if (normalized.length <= 42) return normalized;
  return `${normalized.slice(0, 39).trim()}...`;
}
