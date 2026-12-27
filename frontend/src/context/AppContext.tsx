import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { PropsWithChildren } from "react";
import type { ThemePreference } from "../types";
import {
  loadConversations,
  loadPreferences,
  saveConversations,
  savePreferences,
} from "../utils/storage";
import { AppContext } from "./app-context";

export function AppProvider({ children }: PropsWithChildren) {
  const [conversations, setConversations] = useState(loadConversations);
  const [preferences, setPreferences] = useState(loadPreferences);
  const [storageAvailable, setStorageAvailable] = useState(true);

  useEffect(() => {
    setStorageAvailable(saveConversations(conversations));
  }, [conversations]);

  useEffect(() => {
    setStorageAvailable(savePreferences(preferences));
  }, [preferences]);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const applyTheme = () => {
      const resolved =
        preferences.theme === "system"
          ? media.matches
            ? "dark"
            : "light"
          : preferences.theme;
      document.documentElement.dataset.theme = resolved;
      document.documentElement.style.colorScheme = resolved;
    };
    applyTheme();
    media.addEventListener("change", applyTheme);
    return () => media.removeEventListener("change", applyTheme);
  }, [preferences.theme]);

  const setTheme = useCallback((theme: ThemePreference) => {
    setPreferences((current) => ({ ...current, theme }));
  }, []);

  const setDiagnostics = useCallback((diagnostics: boolean) => {
    setPreferences((current) => ({ ...current, diagnostics }));
  }, []);

  const clearHistory = useCallback(() => {
    setConversations([]);
  }, []);

  const value = useMemo(
    () => ({
      conversations,
      preferences,
      storageAvailable,
      setConversations,
      setTheme,
      setDiagnostics,
      clearHistory,
    }),
    [
      conversations,
      preferences,
      storageAvailable,
      setTheme,
      setDiagnostics,
      clearHistory,
    ],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}
