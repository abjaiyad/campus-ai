import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import { AppProvider } from "../src/context/AppContext";
import {
  getCategories,
  getHealth,
  sendChat,
} from "../src/services/api";

vi.mock("../src/services/api", () => ({
  getCategories: vi.fn(),
  getHealth: vi.fn(),
  sendChat: vi.fn(),
}));

const mockedGetCategories = vi.mocked(getCategories);
const mockedGetHealth = vi.mocked(getHealth);
const mockedSendChat = vi.mocked(sendChat);

const categories = {
  categories: [
    {
      name: "Admissions",
      questions: ["How do I apply for admission?"],
    },
  ],
  quick_actions: [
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
  ],
};

const response = {
  message_id: "assistant-1",
  conversation_id: "conversation-1",
  answer: "The existing stored FAQ answer.",
  decision_type: "answer" as const,
  intent: "admission_process",
  confidence_score: 1,
  response_time_ms: 12,
};

function renderApp() {
  return render(
    <AppProvider>
      <App />
    </AppProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
  vi.clearAllMocks();
  mockedGetHealth.mockResolvedValue({
    status: "healthy",
    application_version: "V1.5",
    nlp_backend_mode: "pure_python_fallback",
    knowledge_base_ready: true,
    faq_count: 46,
  });
  mockedGetCategories.mockResolvedValue(categories);
  mockedSendChat.mockResolvedValue(response);
});

describe("Campus AI frontend", () => {
  it("renders the welcome screen and submits a quick action", async () => {
    const user = userEvent.setup();
    renderApp();
    expect(
      await screen.findByRole("heading", {
        name: "How can I help you?",
      }),
    ).toBeVisible();
    await user.click(
      screen.getByRole("button", {
        name: /Apply for admissionStart your application/i,
      }),
    );
    expect(
      await screen.findByText("The existing stored FAQ answer."),
    ).toBeVisible();
  });

  it("uses Enter to send and Shift+Enter for a newline", async () => {
    const user = userEvent.setup();
    renderApp();
    const textarea = await screen.findByRole("textbox", {
      name: "Ask Campus AI",
    });
    await waitFor(() =>
      expect(textarea).toBeEnabled(),
    );
    await user.type(textarea, "Hello");
    await user.keyboard("{Shift>}{Enter}{/Shift}");
    expect(textarea).toHaveValue("Hello\n");
    await user.keyboard("{Enter}");
    await waitFor(() =>
      expect(mockedSendChat).toHaveBeenCalledWith(
        "Hello",
        expect.any(String),
        expect.any(AbortSignal),
      ),
    );
  });

  it("prevents empty submissions", async () => {
    const user = userEvent.setup();
    renderApp();
    const send = await screen.findByRole("button", {
      name: "Send message",
    });
    expect(send).toBeDisabled();
    await user.type(
      screen.getByRole("textbox", { name: "Ask Campus AI" }),
      "   ",
    );
    expect(send).toBeDisabled();
    expect(mockedSendChat).not.toHaveBeenCalled();
  });

  it("preserves draft text and retries a failed request", async () => {
    const user = userEvent.setup();
    mockedSendChat
      .mockRejectedValueOnce(new Error("Network failure"))
      .mockResolvedValueOnce(response);
    renderApp();
    const textarea = await screen.findByRole("textbox", {
      name: "Ask Campus AI",
    });
    await waitFor(() =>
      expect(textarea).toBeEnabled(),
    );
    await user.type(textarea, "How do I apply?");
    await user.click(
      screen.getByRole("button", { name: "Send message" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Network failure",
    );
    expect(textarea).toHaveValue("How do I apply?");
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(
      await screen.findByText("The existing stored FAQ answer."),
    ).toBeVisible();
  });

  it("rejects a late response from a previous conversation", async () => {
    const user = userEvent.setup();
    let resolveOld: ((value: typeof response) => void) | undefined;
    mockedSendChat
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            resolveOld = resolve;
          }),
      )
      .mockResolvedValueOnce({
        ...response,
        message_id: "assistant-2",
        answer: "Second conversation answer.",
      });
    renderApp();
    const textarea = await screen.findByRole("textbox", {
      name: "Ask Campus AI",
    });
    await waitFor(() =>
      expect(textarea).toBeEnabled(),
    );
    await user.type(textarea, "Old question");
    await user.click(
      screen.getByRole("button", { name: "Send message" }),
    );
    await user.click(
      screen.getByRole("button", { name: "New chat" }),
    );
    const newTextarea = await screen.findByRole("textbox", {
      name: "Ask Campus AI",
    });
    await waitFor(() =>
      expect(newTextarea).toBeEnabled(),
    );
    await user.type(newTextarea, "New question");
    await user.click(
      screen.getByRole("button", { name: "Send message" }),
    );
    expect(
      await screen.findByText("Second conversation answer."),
    ).toBeVisible();
    resolveOld?.(response);
    await waitFor(() =>
      expect(
        screen.queryByText("The existing stored FAQ answer."),
      ).not.toBeInTheDocument(),
    );
  });

  it("persists and reopens a conversation", async () => {
    const user = userEvent.setup();
    const first = renderApp();
    const textarea = await screen.findByRole("textbox", {
      name: "Ask Campus AI",
    });
    await waitFor(() =>
      expect(textarea).toBeEnabled(),
    );
    await user.type(textarea, "How do I apply?");
    await user.click(
      screen.getByRole("button", { name: "Send message" }),
    );
    await screen.findByText("The existing stored FAQ answer.");
    await waitFor(() =>
      expect(window.localStorage.getItem("campus-ai.conversations.v1")).toContain(
        "How do I apply?",
      ),
    );
    first.unmount();
    renderApp();
    await user.click(
      await screen.findByRole("button", {
        name: "How do I apply?",
      }),
    );
    expect(
      await screen.findByText("The existing stored FAQ answer."),
    ).toBeVisible();
  });

  it("recovers from corrupted local storage", async () => {
    window.localStorage.setItem(
      "campus-ai.conversations.v1",
      "{corrupted",
    );
    renderApp();
    expect(
      await screen.findByRole("heading", {
        name: "How can I help you?",
      }),
    ).toBeVisible();
  });

  it("switches themes and persists the preference", async () => {
    const user = userEvent.setup();
    renderApp();
    await user.click(
      await screen.findByRole("button", { name: "Open settings" }),
    );
    await user.click(
      screen.getByRole("button", { name: "Light" }),
    );
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(
      window.localStorage.getItem("campus-ai.preferences.v1"),
    ).toContain('"theme":"light"');
  });

  it("renames and deletes a conversation", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "prompt").mockReturnValue("Renamed chat");
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderApp();
    await user.click(
      await screen.findByRole("button", {
        name: /Apply for admissionStart your application/i,
      }),
    );
    await screen.findByText("The existing stored FAQ answer.");
    await user.click(
      await screen.findByRole("button", {
        name: "Rename How do I apply for admission?",
      }),
    );
    expect(
      await screen.findByRole("button", { name: "Renamed chat" }),
    ).toBeVisible();
    await user.click(
      screen.getByRole("button", {
        name: "Delete Renamed chat",
      }),
    );
    expect(
      screen.queryByRole("button", { name: "Renamed chat" }),
    ).not.toBeInTheDocument();
  });

  it("clears history after confirmation", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderApp();
    await user.click(
      await screen.findByRole("button", {
        name: /Apply for admissionStart your application/i,
      }),
    );
    await screen.findByText("The existing stored FAQ answer.");
    await user.click(
      screen.getByRole("button", { name: "Open settings" }),
    );
    await user.click(
      screen.getByRole("button", {
        name: "Clear conversation history",
      }),
    );
    expect(document.querySelector(".conversation-open")).toBeNull();
  });

  it("exports text and JSON conversations", async () => {
    const user = userEvent.setup();
    const createObjectURL = vi.fn(() => "blob:campus-ai");
    const revokeObjectURL = vi.fn();
    const anchorClick = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => undefined);
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: createObjectURL,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      value: revokeObjectURL,
    });
    renderApp();
    await user.click(
      await screen.findByRole("button", {
        name: /Apply for admissionStart your application/i,
      }),
    );
    await screen.findByText("The existing stored FAQ answer.");
    await user.click(
      screen.getByRole("button", {
        name: "Export conversation as text",
      }),
    );
    await user.click(screen.getByRole("button", { name: "JSON" }));
    expect(createObjectURL).toHaveBeenCalledTimes(2);
    expect(revokeObjectURL).toHaveBeenCalledTimes(2);
    expect(anchorClick).toHaveBeenCalledTimes(2);
  });

  it("handles backend offline state", async () => {
    mockedGetHealth.mockRejectedValueOnce(
      new Error("Local backend is unavailable."),
    );
    renderApp();
    expect(
      await screen.findByText("Local backend is unavailable."),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Send message" }),
    ).toBeDisabled();
  });

  it("copies an assistant response", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });
    renderApp();
    await user.click(
      await screen.findByRole("button", {
        name: /Apply for admissionStart your application/i,
      }),
    );
    await user.click(
      await screen.findByRole("button", { name: "Copy response" }),
    );
    expect(writeText).toHaveBeenCalledWith(
      "The existing stored FAQ answer.",
    );
  });
});
