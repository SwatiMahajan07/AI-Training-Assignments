"""
Conversational RAG chatbot over your ingested PDF/text documents.

Usage:
    python chatbot.py
"""
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate

import config
from utils.vector_store import load_vector_store

SYSTEM_PROMPT = """You are a helpful assistant answering questions using ONLY the
provided context from the user's documents. If the answer is not contained in
the context, say you don't know instead of guessing. Always be concise and,
where useful, mention which part of the document the answer came from.

Context:
{context}

Question: {question}

Answer:"""


def build_chain():
    embeddings = config.get_embeddings()
    vector_store = load_vector_store(embeddings)
    retriever = vector_store.as_retriever(search_kwargs={"k": config.RETRIEVAL_K})

    llm = config.get_llm()

    memory = ConversationBufferMemory(
        memory_key="chat_history", return_messages=True, output_key="answer"
    )

    prompt = PromptTemplate(
        template=SYSTEM_PROMPT, input_variables=["context", "question"]
    )

    chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        return_source_documents=True,
        combine_docs_chain_kwargs={"prompt": prompt},
    )
    return chain


def format_sources(source_documents):
    seen = set()
    lines = []
    for doc in source_documents:
        src = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        label = f"{src}" + (f" (page {page + 1})" if page is not None else "")
        if label not in seen:
            seen.add(label)
            lines.append(f"  - {label}")
    return "\n".join(lines)


def main():
    print(f"[INFO] LLM_PROVIDER={config.LLM_PROVIDER} | "
          f"EMBEDDING_PROVIDER={config.EMBEDDING_PROVIDER} | "
          f"VECTOR_STORE={config.VECTOR_STORE}")
    print("[INFO] Loading vector store and building chain...")
    chain = build_chain()
    print("\nRAG Chatbot ready. Type 'exit' or 'quit' to stop.\n")

    while True:
        query = input("You: ").strip()
        if query.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if not query:
            continue

        result = chain.invoke({"question": query})
        print(f"\nBot: {result['answer']}\n")

        sources = result.get("source_documents", [])
        if sources:
            print("Sources:")
            print(format_sources(sources))
        print()


if __name__ == "__main__":
    main()
