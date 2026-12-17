import sys
import time
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from chdb import (
    CHROMA_DIR,
    DEFAULT_DOC,
    PDF_DIR,
    embedding_model_status,
    ingested_document_ids,
    ollama_status,
    process_documents,
)
from chatbot import answer_question


st.set_page_config(
    page_title="AI Insurance Knowledge Assistant",
    page_icon="AI",
    layout="wide",
)

st.markdown("""
<style>
.main {
    background: linear-gradient(135deg, #f7fbff 0%, #edf6ff 48%, #f8f1ff 100%);
}
.block-container {
    padding-top: 1.5rem;
    max-width: 1280px;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d5fbd 0%, #6f56d9 58%, #9b57c8 100%);
    border-right: 0;
}
[data-testid="stSidebar"] * {
    color: white !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label {
    background: rgba(255,255,255,.10);
    border: 1px solid rgba(255,255,255,.16);
    border-radius: 12px;
    padding: 8px 10px;
    margin-bottom: 5px;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(255,255,255,.22);
}
h1 {
    background: linear-gradient(90deg, #0868d5, #7453d6, #dc52a2);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.card {
    background: linear-gradient(145deg, #ffffff 20%, #edf7ff 100%);
    border: 1px solid #cfe1ff;
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 8px 24px rgba(65, 105, 190, 0.12);
    transition: transform .18s ease, box-shadow .18s ease;
}
.card:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 28px rgba(65, 105, 190, 0.18);
}
.user-message {
    background: linear-gradient(135deg, #1677ff, #7c4fe0);
    color: white;
    border-radius: 18px 18px 4px 18px;
    padding: 13px 16px;
    margin: 10px 0 10px 20%;
    width: 80%;
    box-shadow: 0 7px 18px rgba(74, 99, 210, .20);
}
.bot-message {
    background: linear-gradient(135deg, #ffffff 0%, #f5f0ff 100%);
    border: 1px solid #dacff8;
    border-radius: 18px 18px 18px 4px;
    padding: 13px 16px;
    margin: 10px 20% 10px 0;
    width: 80%;
    box-shadow: 0 7px 18px rgba(139, 92, 191, .11);
}
.category-card {
    background: linear-gradient(145deg, #ffffff 10%, #e8f4ff 100%);
    border: 1px solid #cae2ff;
    border-radius: 16px;
    padding: 18px;
    min-height: 145px;
    box-shadow: 0 8px 20px rgba(38, 126, 191, .10);
}
.category-card h3 {
    color: #245fbd;
}
div[data-testid="stButton"] button {
    border-radius: 12px;
    border: 1px solid #c9dcff;
    background: linear-gradient(135deg, #eef6ff, #ffffff);
}
div[data-testid="stButton"] button[kind="primary"] {
    border: 0;
    background: linear-gradient(135deg, #1677ff, #7454d8);
    color: white;
    box-shadow: 0 6px 16px rgba(67, 103, 216, .22);
}
[data-testid="stTextInput"] input {
    border-radius: 14px;
    border: 2px solid #d7e5ff;
    background: white;
    padding: 12px;
}
[data-testid="stTextInput"] input:focus {
    border-color: #7454d8;
    box-shadow: 0 0 0 3px rgba(116, 84, 216, .12);
}
[data-testid="stProgress"] > div > div {
    background: linear-gradient(90deg, #1677ff, #7454d8, #dd5ea8);
}
@media (max-width: 768px) {
    .user-message, .bot-message {
        width: 92%;
        margin-left: 8%;
    }
    .bot-message {
        margin-left: 0;
        margin-right: 8%;
    }
}
</style>
""", unsafe_allow_html=True)


def initial_documents():
    documents = []
    if DEFAULT_DOC.exists():
        documents.append(DEFAULT_DOC)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    documents.extend(sorted(PDF_DIR.glob("*"), key=lambda p: p.name.lower()))
    seen = set()
    unique = []
    for path in documents:
        if path.exists() and path.suffix.lower() in {".pdf", ".docx"} and path not in seen:
            seen.add(path)
            unique.append(path)
    return unique


def card(label, value, status=None):
    status_html = f"<br><small>{status}</small>" if status else ""
    st.markdown(
        f'<div class="card"><small>{label}</small><h2 style="margin:.2rem 0;">{value}</h2>{status_html}</div>',
        unsafe_allow_html=True,
    )


if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Hello! I am your AI Knowledge Assistant. Ask me anything about Life, Motor, Travel, Health, or Cars.",
        "sources": [],
    }]
if "selected_category" not in st.session_state:
    st.session_state.selected_category = None
if "processing_stats" not in st.session_state:
    st.session_state.processing_stats = {}

with st.sidebar:
    st.title("AI Knowledge")
    st.caption("Insurance & Knowledge Chatbot")
    page = st.radio(
        "Navigation",
        ["Dashboard", "Chatbot", "Categories", "Plans & Pricing", "Document Management"],
        label_visibility="collapsed",
    )
    st.divider()
    if st.session_state.selected_category:
        st.success(f"Category: {st.session_state.selected_category}")
    st.markdown("**About**")
    st.write("Answers are retrieved from your uploaded document knowledge base.")


documents = initial_documents()

if page == "Dashboard":
    st.title("Dashboard")
    st.write("Knowledge base overview")
    ollama_ok, ollama_models, ollama_status_text = ollama_status()
    embed_ok = embedding_model_status()
    vector_ok = CHROMA_DIR.exists() and (CHROMA_DIR / "chroma.sqlite3").exists()

    col1, col2, col3 = st.columns(3)
    with col1:
        card("Knowledge Categories", "5")
    with col2:
        card("Uploaded Documents", len(documents))
    with col3:
        card("PDF Pages Processed", st.session_state.processing_stats.get("pages_processed", "Not processed"))

    col4, col5, col6 = st.columns(3)
    with col4:
        card("Text Chunks", st.session_state.processing_stats.get("total_chunks", "Not processed"))
    with col5:
        card("Vector Database", "Connected" if vector_ok else "Not initialized", status=ollama_status_text)
    with col6:
        card("Ollama", "Connected" if ollama_ok else "Unavailable",
             status=f"Embedding model {'installed' if embed_ok else 'not found'}")

elif page == "Categories":
    st.title("Knowledge Categories")
    categories = {
        "Life": ("Personal development, relationships, lifestyle and life insurance.", "assets/life.svg"),
        "Motor": ("AC motors, DC motors, maintenance and troubleshooting.", "assets/motor.svg"),
        "Travel": ("Destinations, transportation, planning and travel safety.", "assets/travel.svg"),
        "Health": ("Nutrition, exercise, sleep, hygiene and wellness.", "assets/health.svg"),
        "Cars": ("Car engines, maintenance, safety and fuel efficiency.", "assets/cars.svg"),
    }
    for row_start in range(0, 5, 3):
        cols = st.columns(3)
        for col, (name, (description, image)) in zip(cols, list(categories.items())[row_start:row_start + 3]):
            with col:
                st.image(str(BASE_DIR / image), use_container_width=True)
                st.markdown(
                    f'<h3>{name}</h3><p>{description}</p></div>',
                    unsafe_allow_html=True,
                )
                if st.button(f"Ask about {name}", key=f"cat_{name}"):
                    st.session_state.selected_category = name
                    st.info("Category selected. Open the Chatbot page from the sidebar.")
                    st.rerun()

elif page == "Plans & Pricing":
    st.title("Plans & Pricing")
    st.write("Choose a knowledge plan for the insurance assistant.")

    billing = st.radio(
        "Billing period",
        ["Monthly", "Yearly"],
        horizontal=True,
    )
    st.caption("Yearly plans include 2 months free.")

    plans = {
        "Life": {
            "description": "Life insurance, planning and personal wellbeing",
            "monthly": "$8",
            "yearly": "$80",
            "features": ["Life and term insurance", "Personal planning answers", "10 document searches / day"],
        },
        "Motor": {
            "description": "Motors, machinery and maintenance guidance",
            "monthly": "$7",
            "yearly": "$70",
            "features": ["AC and DC motor knowledge", "Maintenance guidance", "Troubleshooting answers"],
        },
        "Travel": {
            "description": "Travel planning and travel insurance guidance",
            "monthly": "$9",
            "yearly": "$90",
            "features": ["Destination and planning help", "Transport comparisons", "Travel insurance answers"],
        },
        "Health": {
            "description": "Nutrition, wellness and health insurance",
            "monthly": "$10",
            "yearly": "$100",
            "features": ["Health and nutrition answers", "Fitness and wellness help", "Health insurance guidance"],
        },
        "Cars": {
            "description": "Vehicle maintenance, safety and insurance",
            "monthly": "$9",
            "yearly": "$90",
            "features": ["Engine and maintenance help", "Safety system explanations", "Motor insurance guidance"],
        },
    }

    all_plans = list(plans.items())
    for row_start in range(0, len(all_plans), 3):
        cols = st.columns(3)
        for col, (name, plan) in zip(cols, all_plans[row_start:row_start + 3]):
            with col:
                price = plan["yearly"] if billing == "Yearly" else plan["monthly"]
                period = "/ year" if billing == "Yearly" else "/ month"
                st.markdown(
                    f'''
                    <div class="category-card">
                        <h3>{name} Plan</h3>
                        <p>{plan["description"]}</p>
                        <h2>{price} <small>{period}</small></h2>
                        <ul>{"".join(f"<li>{feature}</li>" for feature in plan["features"])}</ul>
                    </div>
                    ''',
                    unsafe_allow_html=True,
                )
                if st.button(f"Choose {name}", key=f"plan_{name}", use_container_width=True):
                    st.session_state.selected_category = name
                    st.success(f"{name} {billing.lower()} plan selected.")

elif page == "Document Management":
    st.title("Document Management")
    uploaded = st.file_uploader(
        "Upload PDF or Word documents",
        type=["pdf", "docx"],
        accept_multiple_files=True,
    )
    if uploaded:
        PDF_DIR.mkdir(parents=True, exist_ok=True)
        for file in uploaded:
            target = PDF_DIR / file.name
            target.write_bytes(file.getbuffer())
        st.success(f"{len(uploaded)} uploaded document(s) saved.")

    st.subheader("Documents")
    current_documents = initial_documents()
    if not current_documents:
        st.info("No documents available.")
    else:
        for path in current_documents:
            col1, col2, col3 = st.columns([5, 2, 2])
            with col1:
                st.write(path.name)
            with col2:
                st.write(f"{path.stat().st_size / 1024:.1f} KB")
            with col3:
                if path.parent == PDF_DIR:
                    if st.button("Delete", key=f"delete_{path.name}"):
                        path.unlink(missing_ok=True)
                        st.rerun()

    if st.button("Process Documents", type="primary", use_container_width=True):
        paths = initial_documents()
        progress = st.progress(0)
        stage = st.empty()
        started = time.time()

        def update(completed, total, stage_name, message):
            progress.progress(min(completed / total if total else 1.0, 1.0))
            stage.markdown(f"**{stage_name}** — {message}")

        try:
            stats = process_documents(paths, update)
            st.session_state.processing_stats = stats
            progress.progress(1.0)
            stage.markdown("**Saving embeddings in ChromaDB** — Processing complete")
            st.success(
                f"Processed {stats['total_chunks']} chunks in "
                f"{stats['processing_time']:.2f} seconds."
            )
            if stats["skipped"]:
                st.info("Already processed: " + ", ".join(stats["skipped"]))
            for error in stats["errors"]:
                st.error(error)
        except Exception as exc:
            st.error(f"Document processing failed: {exc}")

elif page == "Chatbot":
    st.title("Knowledge Chatbot")
    if st.session_state.selected_category:
        st.caption(f"Category filter: {st.session_state.selected_category}")

    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            css_class = "user-message" if message["role"] == "user" else "bot-message"
            st.markdown(
                f'<div class="{css_class}">{message["content"]}</div>',
                unsafe_allow_html=True,
            )
            if message.get("sources"):
                for source in message["sources"]:
                    st.caption(
                        f"Source: {source['filename']} — page {source['page']}"
                    )

    col1, col2 = st.columns([5, 1])
    with col1:
        question = st.text_input(
            "Ask a question",
            placeholder="Ask about Life, Motor, Travel, Health or Cars...",
            label_visibility="collapsed",
        )
    with col2:
        send = st.button("Send", type="primary", use_container_width=True)
    clear = st.button("Clear Chat")
    if clear:
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Hello! I am your AI Knowledge Assistant. Ask me anything about Life, Motor, Travel, Health, or Cars.",
            "sources": [],
        }]
        st.rerun()

    if send and question.strip():
        st.session_state.messages.append({
            "role": "user",
            "content": question.strip(),
            "sources": [],
        })
        with st.spinner("Searching the knowledge base..."):
            try:
                response, sources = answer_question(
                    question.strip(),
                    st.session_state.selected_category,
                )
            except Exception as exc:
                response = f"I couldn't answer this question because the chatbot backend failed: {exc}"
                sources = []
        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "sources": sources,
        })
        st.rerun()
