"""Streamlit chat interface for the Cohere-powered resume file assistant."""

from pathlib import Path

import streamlit as st

from llm_file_assistant import CohereFileAssistant


st.set_page_config(page_title="Resume File Assistant", page_icon="📄", layout="wide")
st.markdown(
    """
    <style>
    :root { color-scheme: light; }
    .stApp {
        background: #f7f8fc !important;
        color: #172033 !important;
        --text-color: #172033;
        --background-color: #f7f8fc;
        --secondary-background-color: #ffffff;
        --primary-color: #315fe8;
    }
    [data-testid="stHeader"] {
        background: #f7f8fc !important;
    }
    [data-testid="stToolbar"] button {
        color: #46546a !important;
        background: #ffffff !important;
        border: 1px solid #d7deea !important;
        border-radius: 8px !important;
    }
    [data-testid="stToolbar"] button svg {
        color: #46546a !important;
        fill: #46546a !important;
        stroke: #46546a !important;
    }
    [data-testid="stAppViewContainer"] { background: #f7f8fc; }
    [data-testid="stMain"] > div {
        max-width: 900px;
        padding: 2.5rem 1.5rem 7rem;
        margin: 0 auto;
    }
    [data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child {
        background: #ffffff !important;
    }
    [data-testid="stSidebar"] {
        min-width: 330px !important;
        max-width: 330px !important;
        border-right: 1px solid #e6eaf2;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] p,
    [data-testid="stMain"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #172033 !important;
    }
    [data-testid="stMain"] h1 {
        font-size: 2.25rem;
        letter-spacing: -0.035em;
        margin-bottom: .35rem;
    }
    [data-testid="stMain"] [data-testid="stCaptionContainer"] p {
        color: #58657a !important;
        font-size: 1rem;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #58657a !important;
        line-height: 1.5;
    }
    [data-testid="stCaptionContainer"] { opacity: 1 !important; }
    [data-testid="stTextInputRootElement"] {
        background: #ffffff !important;
        border: 1px solid #d7deea !important;
        border-radius: 10px !important;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stChatInput"] textarea {
        color: #172033 !important;
        background: #ffffff !important;
        border: 1px solid #d7deea !important;
        border-radius: 10px !important;
    }
    [data-testid="stTextInput"] button {
        color: #46546a !important;
        background: #f1f4f9 !important;
        border-color: #d7deea !important;
    }
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stChatInput"] textarea::placeholder {
        color: #68758a !important;
        opacity: 1;
    }
    [data-testid="stChatInput"] {
        background: #ffffff;
        border: 1px solid #d7deea;
        border-radius: 16px;
        box-shadow: 0 4px 18px rgba(24, 39, 75, .08);
    }
    [data-testid="stBottom"] > div {
        background: rgba(247, 248, 252, .98) !important;
        border-top: 1px solid #e3e8f0;
    }
    [data-testid="stBottomBlockContainer"] {
        background: transparent !important;
    }
    [data-testid="stChatInput"] > div {
        background: #ffffff !important;
        border-radius: 15px !important;
    }
    [data-testid="stChatInput"] textarea {
        min-height: 48px !important;
        padding: 10px 12px !important;
        color: #172033 !important;
        font-size: 16px !important;
        line-height: 1.5 !important;
        background: transparent !important;
        border: 0 !important;
        border-radius: 0 !important;
        box-shadow: none !important;
    }
    [data-testid="stChatInputSubmitButton"] {
        width: 40px !important;
        height: 40px !important;
        color: #475569 !important;
        background: #e8edf5 !important;
        border: 0 !important;
        border-radius: 10px !important;
        opacity: 1 !important;
    }
    [data-testid="stChatInputSubmitButton"]:not(:disabled) {
        color: #ffffff !important;
        background: #315fe8 !important;
    }
    [data-testid="stChatInputSubmitButton"] svg {
        color: inherit !important;
        fill: currentColor !important;
        stroke: currentColor !important;
    }
    [data-testid="stChatMessage"] {
        background: #ffffff !important;
        color: #172033 !important;
        border: 1px solid #e3e8f0;
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin-bottom: .7rem;
    }
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li {
        color: #172033 !important;
        line-height: 1.65;
    }
    [data-testid="stAlertContainer"] {
        background: #edf3ff;
        color: #20345e !important;
        border: 1px solid #c9d8fa;
        border-radius: 12px;
    }
    [data-testid="stAlertContainer"] p {
        color: #20345e !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("Resume assistant")
    st.caption("Your files stay on this computer.")
    api_key = st.text_input("Cohere API key", type="password", help="Used only for this session.")
    workspace = st.text_input(
        "Resume folder",
        value=str(Path.cwd() / "resumes"),
        help="The assistant can access files only inside this folder.",
    )
    model = st.text_input("Cohere model", value="command-a-03-2025")
    st.caption("Your API key is kept in this session and is not saved to a file.")

st.title("Resume File Assistant")
st.caption("Ask questions about your resumes, find skills, or create summaries.")

configuration = (api_key, str(Path(workspace).expanduser().resolve()), model)
if st.session_state.get("assistant_configuration") != configuration:
    st.session_state["assistant_configuration"] = configuration
    st.session_state["chat_history"] = []
    st.session_state.pop("file_assistant", None)

for item in st.session_state.get("chat_history", []):
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

if not api_key:
    st.info("Add your Cohere API key in the sidebar to start chatting.")
elif query := st.chat_input("Ask about your resumes..."):
    st.session_state["chat_history"].append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Working..."):
            try:
                assistant = st.session_state.get("file_assistant")
                if assistant is None:
                    assistant = CohereFileAssistant(api_key, workspace, model)
                    st.session_state["file_assistant"] = assistant
                answer = assistant.ask(query)
                st.markdown(answer or "I couldn't produce a text response. Please try again.")
                st.session_state["chat_history"].append(
                    {"role": "assistant", "content": answer or "I couldn't produce a text response."}
                )
            except Exception as exc:
                st.error(f"Request failed: {exc}")
