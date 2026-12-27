export type ThemePreference = "light" | "dark" | "system";

export type DecisionType = "answer" | "clarification" | "fallback";

export interface ChatResponse {
  message_id: string;
  conversation_id: string;
  answer: string;
  decision_type: DecisionType;
  intent: string | null;
  confidence_score: number | null;
  response_time_ms: number;
}

export interface HealthResponse {
  status: "healthy" | "degraded" | "unavailable";
  application_version: string;
  nlp_backend_mode: string;
  knowledge_base_ready: boolean;
  faq_count: number;
}

export interface Category {
  name: string;
  questions: string[];
}

export interface QuickAction {
  id: string;
  title: string;
  question: string;
}

export interface CategoriesResponse {
  categories: Category[];
  quick_actions: QuickAction[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: number;
  decisionType?: DecisionType;
  intent?: string | null;
  confidenceScore?: number | null;
  responseTimeMs?: number;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: ChatMessage[];
}

export interface Preferences {
  theme: ThemePreference;
  diagnostics: boolean;
}
