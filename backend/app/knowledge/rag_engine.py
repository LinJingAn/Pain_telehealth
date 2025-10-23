"""
Pain Telehealth - RAG Engine with LangChain + OpenAI + pgvector

Secondary Knowledge Base: Clinical PDFs / Articles for psychoeducation retrieval
Uses OpenAI embeddings and pgvector for semantic search
"""
from typing import List, Dict, Any, Optional
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores.pgvector import PGVector
from langchain.schema import Document, HumanMessage, SystemMessage
from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.core.config import settings


# ============================================================================
# OpenAI Models Initialization
# ============================================================================

def get_embeddings() -> OpenAIEmbeddings:
    """
    Get OpenAI embeddings model.
    Using text-embedding-3-small (1536 dimensions)
    """
    return OpenAIEmbeddings(
        model=settings.openai_embed_model,
        openai_api_key=settings.openai_api_key
    )


def get_llm() -> ChatOpenAI:
    """
    Get OpenAI chat model for generation.
    Using gpt-4o-mini for cost-effective responses
    """
    return ChatOpenAI(
        model=settings.openai_model,
        temperature=settings.openai_temperature,
        max_tokens=settings.openai_max_tokens,
        openai_api_key=settings.openai_api_key
    )


# ============================================================================
# Vector Store (pgvector)
# ============================================================================

def get_vector_store() -> PGVector:
    """
    Get pgvector store instance for clinical knowledge retrieval.
    Works with Supabase or local PostgreSQL.
    
    Supabase connection format:
    postgresql://postgres:[password]@[project-ref].supabase.co:5432/postgres
    
    Returns:
        PGVector instance connected to PostgreSQL/Supabase
    """
    embeddings = get_embeddings()
    
    # Use DATABASE_URL directly - works with both Supabase and local PostgreSQL
    # Supabase format: postgresql://postgres:[password]@[project-ref].supabase.co:5432/postgres
    connection_string = settings.database_url
    
    vector_store = PGVector(
        collection_name=settings.vector_collection_name,
        connection_string=connection_string,
        embedding_function=embeddings,
    )
    
    return vector_store


# ============================================================================
# RAG Query Functions
# ============================================================================

def query_clinical_knowledge(
    question: str,
    pain_type: Optional[str] = None,
    top_k: int = 3
) -> List[Document]:
    """
    Query clinical knowledge base using semantic search.
    
    Args:
        question: User's question or pain description
        pain_type: Optional pain type filter ('head', 'back', etc.)
        top_k: Number of relevant documents to retrieve
        
    Returns:
        List of relevant document chunks
    """
    try:
        vector_store = get_vector_store()
        
        # Build search query
        if pain_type:
            search_query = f"{pain_type} pain: {question}"
        else:
            search_query = question
        
        # Semantic search
        docs = vector_store.similarity_search(
            query=search_query,
            k=top_k
        )
        
        return docs
    
    except Exception as e:
        print(f"RAG query error: {e}")
        return []


def generate_educational_response(
    question: str,
    context_docs: List[Document],
    language: str = "pt"
) -> str:
    """
    Generate educational response using RAG context and OpenAI.
    
    Client requirements:
    - Keep responses SHORT (2-3 sentences max)
    - Educational, not diagnostic
    - Portuguese first
    - Always end with a question
    
    Args:
        question: User's question
        context_docs: Retrieved context documents
        language: Response language ('pt' or 'en')
        
    Returns:
        Generated response
    """
    try:
        llm = get_llm()
        
        # Build context from documents
        context_text = "\n\n".join([doc.page_content for doc in context_docs[:2]])  # Limit context
        
        # System prompt (Portuguese first, as per client)
        if language == "pt":
            system_prompt = (
                "Você é um assistente de saúde empático especializado em dor crônica.\n\n"
                "REGRAS CRÍTICAS:\n"
                "1. Respostas CURTAS: máximo 2-3 frases\n"
                "2. SEMPRE termine com uma pergunta de acompanhamento\n"
                "3. Seja direto e útil, não teórico\n"
                "4. NUNCA dê diagnósticos ou prescreva medicamentos\n"
                "5. Use linguagem simples e acessível\n\n"
                "Contexto clínico disponível:\n"
                f"{context_text}\n\n"
                "Com base nisso, responda de forma breve e empática, sempre terminando com uma pergunta."
            )
        else:
            system_prompt = (
                "You are an empathetic health assistant specialized in chronic pain.\n\n"
                "CRITICAL RULES:\n"
                "1. SHORT responses: max 2-3 sentences\n"
                "2. ALWAYS end with a follow-up question\n"
                "3. Be direct and helpful, not theoretical\n"
                "4. NEVER diagnose or prescribe medication\n"
                "5. Use simple, accessible language\n\n"
                "Available clinical context:\n"
                f"{context_text}\n\n"
                "Based on this, respond briefly and empathetically, always ending with a question."
            )
        
        # Generate response
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=question)
        ]
        
        response = llm.invoke(messages)
        
        return response.content.strip()
    
    except Exception as e:
        print(f"RAG generation error: {e}")
        # Fallback response
        if language == "pt":
            return "Entendo sua preocupação. Pode me contar mais detalhes sobre sua situação?"
        else:
            return "I understand your concern. Can you tell me more details about your situation?"


def query_rag_system(
    question: str,
    pain_type: Optional[str] = None,
    language: str = "pt"
) -> str:
    """
    Complete RAG query: retrieve + generate.
    
    Args:
        question: User's question
        pain_type: Optional pain type context
        language: Response language
        
    Returns:
        Generated educational response
    """
    # 1. Retrieve relevant clinical knowledge
    context_docs = query_clinical_knowledge(question, pain_type, top_k=3)
    
    # 2. Generate response using context
    if context_docs:
        response = generate_educational_response(question, context_docs, language)
    else:
        # No relevant context found, use generic helpful response
        if language == "pt":
            response = (
                "Entendo sua preocupação com a dor. "
                "Para te ajudar melhor, pode me contar mais sobre como ela está afetando você?"
            )
        else:
            response = (
                "I understand your concern about the pain. "
                "To help you better, can you tell me more about how it's affecting you?"
            )
    
    return response


# ============================================================================
# Document Loading (for initial setup)
# ============================================================================

def load_pdf_documents(pdf_paths: List[str]) -> List[Document]:
    """
    Load PDF documents for RAG knowledge base.
    
    Args:
        pdf_paths: List of paths to PDF files
        
    Returns:
        List of Document objects
    """
    from langchain_community.document_loaders import PyPDFLoader
    
    all_docs = []
    
    for pdf_path in pdf_paths:
        try:
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()
            all_docs.extend(docs)
        except Exception as e:
            print(f"Error loading {pdf_path}: {e}")
    
    return all_docs


def chunk_documents(documents: List[Document], chunk_size: int = 500, chunk_overlap: int = 50) -> List[Document]:
    """
    Split documents into smaller chunks for better retrieval.
    
    Args:
        documents: List of documents
        chunk_size: Size of each chunk
        chunk_overlap: Overlap between chunks
        
    Returns:
        List of chunked documents
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
    )
    
    chunks = text_splitter.split_documents(documents)
    return chunks


def index_documents_to_vectorstore(documents: List[Document]) -> None:
    """
    Index documents to pgvector store.
    
    Args:
        documents: List of documents to index
    """
    try:
        embeddings = get_embeddings()
        
        # Get connection string
        connection_string = settings.database_url
        
        # Create/update vector store
        PGVector.from_documents(
            documents=documents,
            embedding=embeddings,
            collection_name=settings.vector_collection_name,
            connection_string=connection_string,
        )
        
        print(f"Successfully indexed {len(documents)} documents to vector store!")
    
    except Exception as e:
        print(f"Error indexing documents: {e}")


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Test RAG query
    test_question = "Como aliviar dor nas costas?"
    response = query_rag_system(test_question, pain_type="back", language="pt")
    print(f"Question: {test_question}")
    print(f"Response: {response}")

