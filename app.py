import re

import streamlit as st

from ingestion.upload import load_upload
from retrieval.vector_store import StoreVector
from services.rag_service import RAGService

SAMPLE_QUESTIONS = [
    "What is the refund policy?",
    "How long does a refund take?",
    "Are shipping fees refundable?",
]

st.set_page_config(
    page_title="Document Q&A",
    page_icon=":material/description:",
    layout="centered",
)

st.session_state.setdefault("messages", [])
st.session_state.setdefault("files", {})  # uploaded file ID -> its chunk IDs and error
st.session_state.setdefault("store", None)  # in-memory index of the uploaded files


@st.cache_resource(show_spinner="Loading models...")
def load_rag_service():
    return RAGService()


def source_label(number, source):
    place = f"page {source['page']}"
    if source.get("source"):
        # Escape Markdown so file names show exactly as they are
        name = re.sub(r"([\\`*_\[\]$:~<>])", r"\\\1", source["source"])
        place = f"{name}, {place}"
    return f"Source {number}: {place}"


def show_sources(sources):
    for i, source in enumerate(sources, start=1):
        with st.expander(source_label(i, source)):
            st.text(source["text"])
            st.caption(f"Relevance score: {source['score']:.3f}")


def show_message(message):
    with st.chat_message(message["role"]):
        if message.get("error"):
            st.error(message["content"])
        else:
            st.markdown(message["content"])
        show_sources(message.get("sources", []))


def index_file(file):
    """Read one uploaded file and add it to this session's index."""
    try:
        chunks = load_upload(file.name, file.getvalue())
        if not chunks:
            return {
                "ids": [],
                "error": f"No text found in {file.name}. Scanned PDFs are not supported.",
            }
        if st.session_state.store is None:
            st.session_state.store = StoreVector.in_memory()
        ids = rag.add_document(st.session_state.store, file.file_id, chunks)
        return {"ids": ids, "error": None}
    except Exception as e:
        return {"ids": [], "error": f"Could not read {file.name}: {e}"}


def clear_chat():
    st.session_state.messages = []


with st.sidebar:
    st.header("Your documents")
    uploads = st.file_uploader(
        "Upload PDF or TXT files",
        type=["pdf", "txt"],
        accept_multiple_files=True,
    )
    upload_status = st.container()

    st.header("Try a question")
    sample = None
    for text in SAMPLE_QUESTIONS:
        if st.button(text, width="stretch"):
            sample = text

    st.divider()
    st.button("Clear chat", width="stretch", on_click=clear_chat)

st.header("Document Q&A", divider="green", anchor=False)
st.caption("Ask about your documents. Each answer shows the files and pages it came from.")

typed = st.chat_input("Type your question")
question = sample or (typed or "").strip()

try:
    rag = load_rag_service()
except Exception as e:
    st.error(f"The app could not start: {e}")
    st.stop()

# Only new files are read and indexed; files already added are left alone.
files = st.session_state.files
current_ids = {file.file_id for file in uploads}

for file_id in [file_id for file_id in files if file_id not in current_ids]:
    if files[file_id]["ids"]:
        st.session_state.store.collection.delete(ids=files[file_id]["ids"])
    del files[file_id]

for file in uploads:
    if file.file_id not in files:
        with upload_status, st.spinner(f"Reading {file.name}..."):
            files[file.file_id] = index_file(file)

for info in files.values():
    if info["error"]:
        upload_status.error(info["error"])

for message in st.session_state.messages:
    show_message(message)

if question and uploads and not any(info["ids"] for info in files.values()):
    st.warning("None of the uploaded files could be read. Remove them or upload another.")
elif question:
    user_message = {"role": "user", "content": question}
    st.session_state.messages.append(user_message)
    show_message(user_message)

    with st.chat_message("assistant"):
        answer_slot = st.empty()
        try:
            # With no uploads, search the already indexed documents
            store = st.session_state.store if uploads else None
            sources = rag.find_sources(question, vector_store=store)
            # Sources are quick to find, so show them while Gemini writes
            show_sources(sources)
            with answer_slot, st.spinner("Writing the answer..."):
                answer = rag.answer(question, sources)
            answer_slot.markdown(answer)
            reply = {"role": "assistant", "content": answer, "sources": sources}
        except Exception as e:
            message = f"Could not get an answer: {e}"
            answer_slot.error(message)
            reply = {"role": "assistant", "content": message, "error": True}

    st.session_state.messages.append(reply)
