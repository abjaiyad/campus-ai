import { createContext, useContext } from "react";
import type {
  Dispatch,
  SetStateAction,
} from "react";
import type {
  Conversation,
  Preferences,
  ThemePreference,
} from "../types";

export interface AppContextValue {
  conversations: Conversation[];
  preferences: Preferences;
  storageAvailable: boolean;
  setConversations: Dispatch<SetStateAction<Conversation[]>>;
  setTheme: (theme: ThemePreference) => void;
  setDiagnostics: (enabled: boolean) => void;
  clearHistory: () => void;
}

export const AppContext = createContext<AppContextValue | null>(null);

export function useAppContext(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error("useAppContext must be used inside AppProvider");
  }
  return context;
}
