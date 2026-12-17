import os

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from chdb import OLLAMA_URL, get_vector_store


CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2")
NO_ANSWER = "I couldn't find sufficient information about this topic in my knowledge base."


def retrieve(question: str, category: str | None = None, k: int = 5):
    vector_store = get_vector_store()
    search_question = f"{category}: {question}" if category else question
    search_filter = None
    if category:
        search_filter = {"category": category.lower()}
    try:
        return vector_store.similarity_search_with_score(
            search_question,
            k=k,
            filter=search_filter,
        )
    except Exception:
        return vector_store.similarity_search_with_score(search_question, k=k)


def answer_question(question: str, category: str | None = None):
    matches = retrieve(question, category)
    relevant = [(document, score) for document, score in matches if score is not None]
    if not relevant:
        return NO_ANSWER, []

    context = "\n\n".join(
        f"[Source: {doc.metadata.get('filename', 'Unknown')}, "
        f"page {doc.metadata.get('page', 'N/A')}]\n{doc.page_content}"
        for doc, _ in relevant[:5]
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an insurance knowledge assistant. Answer only from the provided context. "
            "If the context does not contain sufficient information, respond exactly with: "
            f'"{NO_ANSWER}" '
            "Do not invent policy details, prices, or procedures.",
        ),
        ("human", "Category: {category}\n\nContext:\n{context}\n\nQuestion: {question}"),
    ])
    model = ChatOllama(
        model=CHAT_MODEL,
        base_url=OLLAMA_URL,
        temperature=0.1,
    )
    chain = prompt | model | StrOutputParser()
    response = chain.invoke({
        "category": category or "General",
        "context": context,
        "question": question,
    })
    sources = []
    seen = set()
    for document, score in relevant[:5]:
        source = (
            document.metadata.get("filename", "Unknown"),
            document.metadata.get("page", "N/A"),
        )
        if source not in seen:
            seen.add(source)
            sources.append({"filename": source[0], "page": source[1], "score": score})
    return response, sources
