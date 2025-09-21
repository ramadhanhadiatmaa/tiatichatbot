import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage

from illegal_index import ILLEGAL_INDEX
from tools import check_entity_status

st.set_page_config(page_title="TIATI Chatbot", page_icon="🔥", layout="centered")

st.title("🔥 TIATI Chatbot")
st.caption("Virtual assistant seputar investasi ilegal di Indonesia (cek daftar OJK/SWI — *ilegal*).")

with st.sidebar:
    st.subheader("Pengaturan")
    st.caption("Masukkan Google AI Studio API Key untuk mulai.")
    google_api_key = st.text_input("Google AI API Key", type="password")
    reset_button = st.button("Reset Chat")

    st.markdown("---")
    st.markdown("**Catatan:**")
    st.markdown("- Sumber: API publik dari GITHUB.")
    st.markdown("- Hasil **'tidak ditemukan'** ≠ otomatis legal. Tetap verifikasi ke kanal resmi OJK untuk status berizin/terdaftar.")

if not google_api_key:
    st.info("Tambahkan Google AI Studio API Key untuk memulai.", icon="🗝️")
    st.stop()

if ("agent" not in st.session_state) or (getattr(st.session_state, "_last_key", None) != google_api_key):
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=google_api_key,
            temperature=0.2,
        )

        SYSTEM_PROMPT = (
            "Kamu asisten yang ketat terhadap fakta.\n"
            "- Jika user menanyakan legalitas/ilegalitas suatu entitas, domain, email, atau nomor, "
            "WAJIB panggil tool `check_entity_status` dengan query dari pengguna.\n"
            "- Jika ada hasil, jelaskan ringkas dalam bahasa Indonesia: tampilkan status **ILEGAL**, "
            "nama resmi, tipe entitas, tanggal input, dan bukti kecocokan (mis. domain/email yang cocok).\n"
            "- Jika tidak ada kecocokan, katakan **tidak ditemukan** pada daftar ilegal saat ini. "
            "Ingatkan bahwa ini bukan jaminan legal, dan sarankan verifikasi di kanal resmi OJK.\n"
            "- Jangan berandai-andai. Jangan menyatakan LEGAL tanpa basis data resmi berizin/terdaftar."
        )

        st.session_state.agent = create_react_agent(
            model=llm,
            tools=[check_entity_status],
            prompt=SYSTEM_PROMPT,
        )
        st.session_state._last_key = google_api_key
        st.session_state.pop("messages", None)
    except Exception as e:
        st.error(f"Invalid API Key atau konfigurasi error: {e}")
        st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

if st.session_state.get("messages") and 'reset_button' in locals() and reset_button:
    st.session_state.pop("messages", None)
    st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

try:
    ILLEGAL_INDEX.load_if_needed(force=False)
except Exception as e:
    st.warning(f"Peringatan memuat data awal: {e}")

prompt = st.chat_input("Apa yang kamu pikirkan")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        history = []
        for m in st.session_state.messages:
            if m["role"] == "user":
                history.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                history.append(AIMessage(content=m["content"]))

        resp = st.session_state.agent.invoke({"messages": history})
        if "messages" in resp and len(resp["messages"]) > 0:
            answer = resp["messages"][-1].content
        else:
            answer = "Maaf, saya tidak dapat menjawab pertanyaan tersebut."
    except Exception as e:
        answer = f"Terjadi kesalahan: {e}"

    with st.chat_message("assistant"):
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
