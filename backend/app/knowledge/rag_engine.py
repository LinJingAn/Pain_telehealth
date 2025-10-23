"""
Pain Telehealth - RAG Engine with LangChain + OpenAI + pgvector (2025)
LangChain + OpenAI + Supabase (pgvector)
Secondary Knowledge Base: Clinical PDFs / Articles for psychoeducation retrieval
"""

import warnings
from typing import List, Optional
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_postgres import PGVector
from langchain.schema import Document, HumanMessage, SystemMessage
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.core.config import settings

# ----------------------------------------------------------------------------
# Suppress non-critical deprecation warnings
# ----------------------------------------------------------------------------
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*pending deprecation.*")


# ============================================================================
# OpenAI Models Initialization
# ============================================================================

def get_embeddings() -> OpenAIEmbeddings:
    """Return OpenAI embedding model."""
    return OpenAIEmbeddings(
        model=settings.openai_embed_model,
        openai_api_key=settings.openai_api_key,
    )


def get_llm() -> ChatOpenAI:
    """Return OpenAI chat model (gpt-4o-mini by default)."""
    return ChatOpenAI(
        model=settings.openai_model,
        temperature=settings.openai_temperature,
        max_tokens=settings.openai_max_tokens,
        openai_api_key=settings.openai_api_key,
    )


# ============================================================================
# Vector Store (pgvector / Supabase)
# ============================================================================

def get_vector_store() -> PGVector:
    """
    Create or connect to pgvector store for clinical knowledge retrieval.
    Compatible with Supabase or local PostgreSQL.
    """
    embeddings = get_embeddings()

    # Works with both Supabase and local PostgreSQL
    connection = settings.database_url  # postgresql://user:pass@host:5432/dbname

    vector_store = PGVector(
        embeddings=embeddings,
        connection=connection,
        collection_name=settings.vector_collection_name,
    )
    return vector_store


# ============================================================================
# RAG Query Functions
# ============================================================================

def query_clinical_knowledge(
    question: str,
    pain_type: Optional[str] = None,
    top_k: int = 3,
) -> List[Document]:
    """Semantic retrieval from clinical knowledge base."""
    try:
        vector_store = get_vector_store()
        search_query = f"{pain_type} pain: {question}" if pain_type else question
        return vector_store.similarity_search(search_query, k=top_k)
    except Exception as e:
        print(f"RAG query error: {e}")
        return []


def generate_educational_response(
    question: str,
    context_docs: List[Document],
    language: str = "pt",
) -> str:
    """Generate a short, empathetic educational answer using retrieved context."""
    try:
        llm = get_llm()
        context_text = "\n\n".join([doc.page_content for doc in context_docs[:2]])

        if language == "pt":
            system_prompt = (
                "Você é um assistente de saúde empático especializado em dor crônica.\n\n"
                "REGRAS:\n"
                "1. Respostas curtas (máx. 2-3 frases)\n"
                "2. Sempre termine com uma pergunta\n"
                "3. Seja direto e útil\n"
                "4. Não ofereça diagnósticos nem medicamentos\n"
                "5. Use linguagem simples\n\n"
                f"Contexto clínico:\n{context_text}\n\n"
                "Com base nisso, responda brevemente e com empatia, terminando com uma pergunta."
            )
        else:
            system_prompt = (
                "You are an empathetic health assistant specialized in chronic pain.\n\n"
                "RULES:\n"
                "1. Short replies (max 2-3 sentences)\n"
                "2. Always end with a question\n"
                "3. Be direct and helpful\n"
                "4. Never diagnose or prescribe\n"
                "5. Use simple language\n\n"
                f"Clinical context:\n{context_text}\n\n"
                "Based on this, respond briefly and empathetically, ending with a question."
            )

        messages = [SystemMessage(content=system_prompt), HumanMessage(content=question)]
        response = llm.invoke(messages)
        return response.content.strip()

    except Exception as e:
        print(f"RAG generation error: {e}")
        return (
            "Entendo sua preocupação. Pode me contar mais detalhes sobre sua situação?"
            if language == "pt"
            else "I understand your concern. Can you tell me more details about your situation?"
        )


def query_rag_system(
    question: str,
    pain_type: Optional[str] = None,
    language: str = "pt",
) -> str:
    """Full RAG flow: retrieve + generate."""
    context_docs = query_clinical_knowledge(question, pain_type, top_k=3)
    if context_docs:
        return generate_educational_response(question, context_docs, language)

    return (
        "Entendo sua preocupação com a dor. Pode me contar mais sobre como ela está afetando você?"
        if language == "pt"
        else "I understand your concern about the pain. Can you tell me more about how it's affecting you?"
    )


# ============================================================================
# Document Loading & Indexing
# ============================================================================

def load_pdf_documents(pdf_paths: List[str]) -> List[Document]:
    """Load and parse PDF files into LangChain Document objects."""
    from langchain_community.document_loaders import PyPDFLoader
    all_docs = []
    for pdf_path in pdf_paths:
        try:
            loader = PyPDFLoader(pdf_path)
            all_docs.extend(loader.load())
        except Exception as e:
            print(f"Error loading {pdf_path}: {e}")
    return all_docs


def chunk_documents(
    documents: List[Document], chunk_size: int = 500, chunk_overlap: int = 50
) -> List[Document]:
    """Split long documents into overlapping text chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap, length_function=len
    )
    return splitter.split_documents(documents)


def index_documents_to_vectorstore(documents: List[Document]) -> None:
    """Embed and store document chunks in the pgvector index."""
    try:
        embeddings = get_embeddings()
        connection = settings.database_url
        PGVector.from_documents(
            documents=documents,
            embeddings=embeddings,
            connection=connection,
            collection_name=settings.vector_collection_name,
        )
        print(f"✅ Indexed {len(documents)} documents into vector store.")
    except Exception as e:
        print(f"Error indexing documents: {e}")


# ============================================================================
# Example Test
# ============================================================================

if __name__ == "__main__":
    test_question = "Como aliviar dor nas costas?"
    answer = query_rag_system(test_question, pain_type="back", language="pt")
    print(f"Question: {test_question}")
    print(f"Response: {answer}")
