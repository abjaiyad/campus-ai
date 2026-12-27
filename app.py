"""Campus AI - a simple, local college FAQ assistant."""

import html
from pathlib import Path

import streamlit as st

from chatbot import CollegeFAQChatbot


APP_NAME = "Campus AI"
APP_VERSION = "V1.4.1"
APP_SUBTITLE = "Your personal campus assistant."

WELCOME_MESSAGE = (
    "Hello! I am Campus AI, your local college FAQ assistant. Ask me "
    "about admission, courses, fees, scholarships, library, hostel, "
    "placements, examinations, attendance, timings, transportation, "
    "campus facilities, or contact information."
)

DEMO_DISCLAIMER = (
    "Demo only: College details are fictional. Verify before real use."
)

SVG_ICONS = {
    "cap": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M2.5 9 12 4l9.5 5L12 14 2.5 9Z" fill="currentColor"/>'
        '<path d="M6.5 11.3v4.2c0 1.7 2.5 3.1 5.5 3.1s5.5-1.4 5.5-3.1v-4.2'
        'L12 14l-5.5-2.7Z" fill="currentColor" opacity=".72"/>'
        '</svg>'
    ),
    "admissions": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M6 2h9l4 4v16H6V2Zm8 1.5V7h3.5L14 3.5ZM8.5 11h7v1.5h-7V11Zm0 '
        '3.5h7V16h-7v-1.5Zm0 3.5h5V19h-5v-1Z" fill="currentColor"/>'
        '</svg>'
    ),
    "courses": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5v-15ZM6.5 '
        '5A.5.5 0 0 0 6 5.5V18c.14-.02.3-.03.5-.03H18V5H6.5ZM8 7h7v1.5H8V7Zm0 3h7v1.5H8V10Z" '
        'fill="currentColor"/>'
        '</svg>'
    ),
    "scholarship": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M12 2 3 6.5 12 11l7-3.5V13h2V6.5L12 2Zm-5 8.2V15c0 2.1 2.2 3.8 5 3.8s5-1.7 '
        '5-3.8v-4.8l-5 2.5-5-2.5Z" fill="currentColor"/>'
        '</svg>'
    ),
    "library": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M5 3h14v18H5V3Zm2 2v14h10V5H7Zm2 2h6v1.5H9V7Zm0 3h6v1.5H9V10Zm0 3h4v1.5H9V13Z" '
        'fill="currentColor"/>'
        '</svg>'
    ),
    "campus": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M3 21V8l9-5 9 5v13h-7v-6h-4v6H3Zm2-2h3v-6h8v6h3V9.2l-7-3.9-7 3.9V19Z" '
        'fill="currentColor"/>'
        '</svg>'
    ),
    "placement": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M9 3h6l1 3h4v14H4V6h4l1-3Zm1.7 1.5-.4 1.5h3.4l-.4-1.5h-2.6ZM6 8v10h12V8H6Zm3 '
        '2h6v1.5H9V10Zm0 3h6v1.5H9V13Z" fill="currentColor"/>'
        '</svg>'
    ),
    "contact": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M4 4h16v13H7l-3 3V4Zm3 4v2h10V8H7Zm0 4v2h7v-2H7Z" fill="currentColor"/>'
        '</svg>'
    ),
    "student": (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 8c0-3.3 3.1-6 7-6s7 2.7 7 6H5Z" '
        'fill="currentColor"/>'
        '</svg>'
    ),
}

SIDEBAR_CATEGORIES = {
    "Admissions": [
        "admissions",
        "How do I apply for admission?",
        "What is the admission deadline?",
    ],
    "Courses and Fees": [
        "courses",
        "Which courses are available?",
        "What are the course fees?",
    ],
    "Scholarships": [
        "scholarship",
        "Are scholarships available?",
        "How do I apply for a scholarship?",
    ],
    "Library": [
        "library",
        "What are the library timings?",
        "How many books can I borrow?",
    ],
    "Hostel and Campus Life": [
        "campus",
        "Does the college have hostels?",
        "What facilities are available on campus?",
    ],
    "Placements": [
        "placement",
        "What is the placement record?",
        "Which companies visit for placements?",
    ],
    "Contact Information": [
        "contact",
        "What is the college contact information?",
        "When is the college office open?",
    ],
}

QUICK_ACTIONS = [
    (
        "admissions",
        "Apply for admission",
        "Start your application and see the process.",
        "How do I apply for admission?",
    ),
    (
        "courses",
        "Explore courses",
        "Browse available programs and subjects.",
        "Which courses are available?",
    ),
    (
        "campus",
        "Campus facilities",
        "Learn about campus services and spaces.",
        "What facilities are available on campus?",
    ),
    (
        "placement",
        "Career support",
        "Find placement training and career help.",
        "Is placement training provided?",
    ),
]


def add_page_styles():
    """Add focused layout styles without overriding the native theme."""
    st.markdown(
        """
        <style>
        [data-testid="stMainBlockContainer"] {
            max-width: 980px;
            padding-top: 60px;
            padding-bottom: 0.5rem;
        }
        main [data-testid="stMainBlockContainer"]
        > [data-testid="stVerticalBlock"] {
            gap: 0.5rem;
        }
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div:first-child,
        [data-testid="stSidebarContent"] {
            width: 270px !important;
            min-width: 270px !important;
        }
        [data-testid="stSidebar"] {
            border-right: 1px solid #334155;
        }
        @media (min-width: 761px) {
            [data-testid="stToolbar"] {
                display: none !important;
            }
            [data-testid="stSidebar"] {
                transform: none !important;
                visibility: visible !important;
            }
            [data-testid="stExpandSidebarButton"] {
                display: none !important;
            }
        }
        @media (max-width: 760px) {
            [data-testid="stHeader"] {
                z-index: 1000;
                pointer-events: none;
            }
            [data-testid="stToolbar"] {
                pointer-events: none;
            }
            [data-testid="stExpandSidebarButton"] {
                pointer-events: auto;
            }
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            line-height: 1.45;
        }
        [data-testid="stSidebar"] button {
            border-radius: 10px;
            min-height: 2.35rem;
            text-align: left;
            justify-content: flex-start;
            padding-left: 0.65rem;
        }
        [data-testid="stSidebar"] button[kind="primary"] {
            background: #2563EB;
            border-color: #2563EB;
            color: #F8FAFC;
            font-weight: 700;
        }
        [data-testid="stSidebar"] button[kind="secondary"] {
            background: #111827;
            border-color: #334155;
            color: #F8FAFC;
        }
        main [data-testid="stHorizontalBlock"]:has(.quick-action-card) {
            gap: 0.7rem;
        }
        main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card) {
            padding: 0.55rem;
            gap: 0.5rem;
            border: 1px solid #334155;
            border-radius: 16px;
            background: #1E293B;
            transition: border-color 120ms ease, background 120ms ease;
        }
        main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card):hover {
            border-color: #60A5FA;
            background: #24334a;
        }
        main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card)
        button[kind="secondary"] {
            min-height: 2.35rem;
            border: 1px solid #334155;
            border-radius: 10px;
            background: #2563EB;
            color: #F8FAFC;
            font-weight: 700;
            white-space: normal;
        }
        main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card)
        button[kind="secondary"]:hover {
            border-color: #60A5FA;
            background: #1D4ED8;
        }
        [data-testid="stChatInput"] {
            width: 100% !important;
            max-width: 980px;
            margin: 0 auto;
            background: #1E293B;
            border: 1px solid #334155;
            border-radius: 18px;
        }
        [data-testid="stChatInput"] textarea {
            color: #F8FAFC;
        }
        [data-testid="stBottom"] > div > div {
            width: min(980px, 100%) !important;
            max-width: 980px !important;
        }
        [data-testid="stBottomBlockContainer"] {
            padding: 16px 16px 16px !important;
        }
        [data-testid="stBottom"]
        [data-testid="stElementContainer"]:has([data-testid="stChatInput"]),
        [data-testid="stBottom"]
        [data-testid="stVerticalBlock"]:has([data-testid="stChatInput"]) {
            width: 100% !important;
            max-width: 100% !important;
        }
        [data-testid="stChatInput"] textarea::placeholder {
            color: #94A3B8;
            opacity: 1;
        }
        [data-testid="stChatInput"] button {
            background: #2563EB;
            border-radius: 12px;
            color: #F8FAFC;
        }
        .campus-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin-bottom: 0.35rem;
        }
        .campus-logo {
            display: grid;
            place-items: center;
            width: 2.45rem;
            height: 2.45rem;
            border-radius: 12px;
            background: #2563EB;
            color: #F8FAFC;
        }
        .campus-logo svg {
            width: 1.45rem;
            height: 1.45rem;
        }
        .campus-brand-name {
            color: #F8FAFC;
            font-size: 1.25rem;
            font-weight: 750;
        }
        .campus-version {
            color: #94A3B8;
            font-size: 0.78rem;
        }
        .campus-status {
            display: flex;
            align-items: center;
            gap: 0.45rem;
            color: #94A3B8;
            font-size: 0.85rem;
            margin-top: 0.55rem;
        }
        .campus-status-dot {
            width: 0.55rem;
            height: 0.55rem;
            border-radius: 50%;
            background: #22C55E;
            box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.14);
        }
        .welcome-screen {
            text-align: center;
            padding: 0 0 0.5rem;
        }
        .welcome-icon {
            display: grid;
            place-items: center;
            width: 3rem;
            height: 3rem;
            margin: 0 auto 0.5rem;
            border: 1px solid #334155;
            border-radius: 22px;
            background: #1E293B;
            color: #60A5FA;
        }
        .welcome-icon svg {
            width: 1.8rem;
            height: 1.8rem;
        }
        .welcome-screen h1 {
            color: #F8FAFC;
            font-size: clamp(2rem, 3vw, 2.25rem);
            line-height: 1.12;
            margin: 0 0 0.25rem;
            padding: 0 0 0.25rem;
            letter-spacing: -0.035em;
            white-space: normal;
            width: 100%;
        }
        .welcome-screen p {
            color: #94A3B8;
            font-size: 1rem;
            margin: 0;
        }
        .quick-action-card {
            min-height: 4.25rem;
        }
        .quick-action-card-header {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            color: #F8FAFC;
            font-size: 1rem;
            font-weight: 700;
        }
        .quick-action-card-icon {
            display: grid;
            place-items: center;
            width: 2rem;
            height: 2rem;
            border-radius: 9px;
            background: #2563EB;
            color: #F8FAFC;
        }
        .quick-action-card-icon svg {
            width: 1.1rem;
            height: 1.1rem;
        }
        .quick-action-card p {
            color: #94A3B8;
            font-size: 0.88rem;
            line-height: 1.45;
            margin: 0.35rem 0 0;
        }
        .sidebar-icon {
            display: grid;
            place-items: center;
            width: 1.35rem;
            height: 1.35rem;
            color: #60A5FA;
        }
        .sidebar-icon svg {
            width: 1.1rem;
            height: 1.1rem;
        }
        .campus-message {
            width: fit-content;
            max-width: 92%;
            padding: 0.85rem 1rem;
            border: 1px solid #334155;
            border-radius: 18px;
            color: #F8FAFC;
            font-size: 0.96rem;
            line-height: 1.55;
            overflow-wrap: anywhere;
            word-break: normal;
        }
        .campus-message.assistant {
            background: #1E293B;
            border-bottom-left-radius: 6px;
        }
        .campus-message.student {
            margin-left: auto;
            background: #2563EB;
            border-color: #2563EB;
            border-bottom-right-radius: 6px;
        }
        .campus-message-avatar {
            display: inline-block;
            margin-right: 0.55rem;
            width: 1.15rem;
            height: 1.15rem;
            color: #60A5FA;
            vertical-align: middle;
        }
        .campus-message-avatar svg {
            width: 1.15rem;
            height: 1.15rem;
        }
        .campus-message-content {
            display: inline;
        }
        .campus-disclaimer {
            color: #94A3B8;
            font-size: 0.78rem;
            line-height: 1.45;
            margin: 0.35rem 0 0.7rem;
        }
        @media (max-width: 760px) {
            [data-testid="stMainBlockContainer"] {
                padding-left: 1rem;
                padding-right: 1rem;
                padding-bottom: 0.5rem;
            }
            .welcome-screen {
                padding-top: 0.25rem;
            }
            .welcome-icon {
                width: 3rem;
                height: 3rem;
                margin-bottom: 0.5rem;
            }
            .welcome-screen h1 {
                font-size: 1.8rem;
                line-height: 1.05;
                margin-bottom: 0.25rem;
            }
            .welcome-screen p {
                font-size: 0.9rem;
            }
            .campus-message {
                max-width: 100%;
            }
            main [data-testid="stHorizontalBlock"]:has(.quick-action-card) {
                flex-direction: column !important;
                gap: 0.45rem;
            }
            main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card) {
                padding: 0.55rem;
            }
            .quick-action-card {
                min-height: 0;
            }
            .quick-action-card-header {
                font-size: 0.9rem;
            }
            .quick-action-card-icon {
                width: 1.65rem;
                height: 1.65rem;
            }
            .quick-action-card p {
                font-size: 0.78rem;
                line-height: 1.25;
                margin-top: 0.25rem;
            }
            main [data-testid="stVerticalBlock"][data-test-wrap="false"]:has(.quick-action-card)
            button[kind="secondary"] {
                min-height: 2.1rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_session():
    """Create chat history and the chatbot for this browser session."""
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "chatbot" not in st.session_state:
        st.session_state.chatbot = CollegeFAQChatbot()

    if "active_category" not in st.session_state:
        st.session_state.active_category = None


def add_question_and_answer(question):
    """Add a student question and the local chatbot answer to history."""
    st.session_state.messages.append(
        {"role": "user", "content": question}
    )
    answer = st.session_state.chatbot.get_response(question)
    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )


def clear_conversation():
    """Reset the conversation and return to the welcome screen."""
    st.session_state.messages = []
    st.session_state.active_category = None
    st.session_state["campus_chat_input"] = None


def show_sidebar():
    """Show Campus AI branding, categories, status and version."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="campus-brand">
                <div class="campus-logo">{SVG_ICONS["cap"]}</div>
                <div>
                    <div class="campus-brand-name">Campus AI</div>
                    <div class="campus-version">{APP_VERSION}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(APP_SUBTITLE)

        new_chat_columns = st.columns([0.35, 3])
        with new_chat_columns[0]:
            st.markdown(
                f'<div class="sidebar-icon">{SVG_ICONS["cap"]}</div>',
                unsafe_allow_html=True,
            )
        with new_chat_columns[1]:
            if st.button(
                "New Chat",
                key="new_chat",
                type="primary",
                use_container_width=True,
            ):
                clear_conversation()
                st.rerun()

        st.markdown("#### Explore")
        for category, category_data in SIDEBAR_CATEGORIES.items():
            icon_name = category_data[0]
            questions = category_data[1:]
            category_key = category.lower().replace(" ", "_")
            category_columns = st.columns([0.35, 3])
            with category_columns[0]:
                st.markdown(
                    f'<div class="sidebar-icon">{SVG_ICONS[icon_name]}</div>',
                    unsafe_allow_html=True,
                )
            with category_columns[1]:
                if st.button(
                    category,
                    key=f"category_{category_key}",
                    use_container_width=True,
                ):
                    st.session_state.active_category = category

            if st.session_state.active_category == category:
                for index, question in enumerate(questions):
                    if st.button(
                        question,
                        key=f"{category_key}_question_{index}",
                        use_container_width=True,
                    ):
                        st.session_state.pending_question = question
                        st.rerun()

        st.divider()
        st.markdown(
            """
            <div class="campus-status">
                <span class="campus-status-dot"></span>
                <span>System online</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(f"Campus AI {APP_VERSION}")
        st.caption(DEMO_DISCLAIMER)


def show_welcome_screen():
    """Display the welcome screen and four quick actions."""
    st.markdown(
        f"""
        <div class="welcome-screen">
            <div class="welcome-icon">{SVG_ICONS["cap"]}</div>
            <h1>How can I help you?</h1>
            <p>Your personal campus assistant.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for row_index in range(2):
        row_actions = QUICK_ACTIONS[row_index * 2:(row_index + 1) * 2]
        columns = st.columns(2)
        for column_index, action in enumerate(row_actions):
            icon_name, label, description, question = action
            action_index = row_index * 2 + column_index
            with columns[column_index]:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div class="quick-action-card">
                            <div class="quick-action-card-header">
                                <span class="quick-action-card-icon">
                                    {SVG_ICONS[icon_name]}
                                </span>
                                <span>{label}</span>
                            </div>
                            <p>{description}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        label,
                        key=f"quick_action_{action_index}",
                        use_container_width=True,
                    ):
                        st.session_state.pending_question = question
                        st.rerun()


def show_message(role, content):
    """Render one aligned message bubble with readable, safe text."""
    safe_content = html.escape(content).replace("\n", "<br>")

    if role == "user":
        columns = st.columns([1, 4])
        message_class = "student"
        avatar = SVG_ICONS["student"]
        target_column = columns[1]
    else:
        columns = st.columns([4, 1])
        message_class = "assistant"
        avatar = SVG_ICONS["cap"]
        target_column = columns[0]

    with target_column:
        st.markdown(
            f"""
            <div class="campus-message {message_class}">
                <span class="campus-message-avatar">{avatar}</span>
                <span class="campus-message-content">{safe_content}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def show_chat_history():
    """Display all messages with right-aligned student bubbles."""
    for message in st.session_state.messages:
        show_message(message["role"], message["content"])


def main():
    """Build and run the Campus AI interface."""
    st.set_page_config(
        page_title="Campus AI",
        page_icon=str(Path(__file__).parent / "assets" / "campus-cap.svg"),
        layout="centered",
        initial_sidebar_state="collapsed",
    )

    initialize_session()
    add_page_styles()
    show_sidebar()

    conversation_started = len(st.session_state.messages) > 0
    if not conversation_started:
        show_welcome_screen()

    pending_question = st.session_state.pop(
        "pending_question", None
    )
    if pending_question:
        add_question_and_answer(pending_question)
        st.rerun()

    if conversation_started:
        show_chat_history()

    st.markdown(
        f'<p class="campus-disclaimer">{DEMO_DISCLAIMER}</p>',
        unsafe_allow_html=True,
    )

    question = st.chat_input(
        "Ask anything about college...",
        key="campus_chat_input",
    )
    if question:
        add_question_and_answer(question)
        st.rerun()


if __name__ == "__main__":
    main()
