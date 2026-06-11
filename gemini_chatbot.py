import streamlit as st
import google.generativeai as genai

st.set_page_config(
    page_title="Gemini 챗봇",
    page_icon="🤖",
    layout="centered",
)

st.markdown("""
<style>
    .main { padding-top: 1rem; }
    .stChatMessage { border-radius: 12px; margin-bottom: 0.5rem; }
</style>
""", unsafe_allow_html=True)

MODEL_ID = "gemini-2.5-flash"

# ── API 키: Streamlit Secrets에서 로드 ────────────────────────────────────────
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except KeyError:
    st.error("❌ GEMINI_API_KEY가 설정되지 않았습니다.\n\n"
             "Streamlit Cloud → App Settings → Secrets 에서 키를 등록해 주세요.")
    st.stop()

# ── 세션 초기화 ───────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_session" not in st.session_state:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name=MODEL_ID,
        system_instruction="당신은 친절하고 유능한 AI 어시스턴트입니다. 한국어로 대화합니다.",
    )
    st.session_state.chat_session = model.start_chat(history=[])


def reset_chat():
    st.session_state.messages = []
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name=MODEL_ID,
        system_instruction="당신은 친절하고 유능한 AI 어시스턴트입니다. 한국어로 대화합니다.",
    )
    st.session_state.chat_session = model.start_chat(history=[])


# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_reset = st.columns([5, 1])
with col_title:
    st.title("🤖 Gemini 챗봇")
    st.caption(f"모델: `{MODEL_ID}`")
with col_reset:
    st.write("")
    if st.button("🗑️ 초기화", use_container_width=True):
        reset_chat()
        st.rerun()

st.divider()

# ── 대화 기록 출력 ────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    avatar = "🧑" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# ── 사용자 입력 ───────────────────────────────────────────────────────────────
user_input = st.chat_input("메시지를 입력하세요...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_input)

    with st.chat_message("assistant", avatar="🤖"):
        placeholder = st.empty()
        full_response = ""
        try:
            response = st.session_state.chat_session.send_message(user_input, stream=True)
            for chunk in response:
                if chunk.text:
                    full_response += chunk.text
                    placeholder.markdown(full_response + "▌")
            placeholder.markdown(full_response)
        except Exception as e:
            full_response = f"오류가 발생했습니다: {e}"
            placeholder.error(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
