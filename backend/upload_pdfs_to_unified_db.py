#!/usr/bin/env python3
"""
Upload PDF files to Unified Vector Database
Extracts, chunks, embeds, and stores clinical PDF content
"""

import asyncio
import os
import sys
import glob
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from app.utils.pdf_loader import extract_pdf_pages
from app.utils.chunker import chunk_text
from app.core.config import settings
from app.services.vector_knowledge_base import get_knowledge_base


async def upload_pdf_to_unified_db(pdf_path: str, kb, category: str = "clinical_evidence"):
    """
    Upload a single PDF to the unified vector database
    
    Args:
        pdf_path: Path to PDF file
        kb: VectorKnowledgeBase instance
        category: Category for classification (default: clinical_evidence)
    
    Returns:
        dict: Upload result summary
    """
    
    filename = os.path.basename(pdf_path)
    
    try:
        # Extract PDF pages
        print(f"  📄 Extracting: {filename}")
        with open(pdf_path, "rb") as f:
            pages = extract_pdf_pages(f)
        
        if not pages:
            return {
                "filename": filename,
                "success": False,
                "error": "No pages extracted",
                "chunks": 0
            }
        
        print(f"  📖 Extracted {len(pages)} pages")
        
        # Chunk the text
        all_chunks = []
        for page_no, text in pages:
            if not text.strip():
                continue
            
            chunks = chunk_text(
                text, 
                chunk_size=settings.chunk_size, 
                overlap=settings.chunk_overlap
            )
            
            for idx, chunk in enumerate(chunks):
                all_chunks.append({
                    "page_no": page_no,
                    "chunk_index": idx,
                    "content": chunk
                })
        
        if not all_chunks:
            return {
                "filename": filename,
                "success": False,
                "error": "No chunks created",
                "chunks": 0
            }
        
        print(f"  ✂️  Created {len(all_chunks)} chunks")
        
        # Generate embeddings and store in unified database
        print(f"  🧠 Generating embeddings and storing...")
        
        inserted = 0
        async with kb.pool.acquire() as conn:
            for chunk in all_chunks:
                try:
                    # Generate embedding
                    embedding = kb.generate_embedding(chunk['content'])
                    
                    # Create title
                    title = f"{filename} - Page {chunk['page_no']}"
                    
                    # Create metadata
                    metadata = {
                        "source": pdf_path,
                        "filename": filename,
                        "page": chunk['page_no'],
                        "chunk": chunk['chunk_index'],
                        "total_chunks": len(all_chunks)
                    }
                    
                    # Insert into unified database
                    await conn.execute('''
                        INSERT INTO pain_knowledge 
                        (category, subcategory, title, content, metadata, embedding)
                        VALUES ($1, $2, $3, $4, $5, $6::vector)
                    ''',
                        category,
                        'pdf_import',
                        title,
                        chunk['content'],
                        str(metadata).replace("'", '"'),  # Convert to JSON-like string
                        str(embedding)
                    )
                    
                    inserted += 1
                    
                    # Progress indicator
                    if inserted % 10 == 0:
                        print(f"    ... {inserted}/{len(all_chunks)} chunks stored")
                
                except Exception as e:
                    print(f"    ⚠️  Failed to store chunk {chunk['chunk_index']}: {str(e)}")
                    continue
        
        return {
            "filename": filename,
            "success": True,
            "pages": len(pages),
            "chunks": inserted,
            "error": None
        }
    
    except Exception as e:
        return {
            "filename": filename,
            "success": False,
            "error": str(e),
            "chunks": 0
        }


async def upload_pdfs_from_directory(directory: str, category: str = "clinical_evidence"):
    """
    Upload all PDF files from a directory to the unified database
    
    Args:
        directory: Directory path or single PDF file path
        category: Category for classification
    """
    
    print("=" * 70)
    print("PDF UPLOAD TO UNIFIED VECTOR DATABASE")
    print("=" * 70)
    
    # Get PDF files
    pdf_files = []
    if os.path.isfile(directory) and directory.endswith(".pdf"):
        pdf_files = [directory]
        directory = os.path.dirname(directory) or "."
    else:
        pdf_files = glob.glob(os.path.join(directory, "*.pdf"))
    
    if not pdf_files:
        print(f"❌ No PDF files found in: {directory}")
        return
    
    print(f"\n📁 Directory: {directory}")
    print(f"📚 Found {len(pdf_files)} PDF file(s)")
    print(f"🏷️  Category: {category}\n")
    
    # Initialize knowledge base
    print("🔌 Connecting to unified vector database...")
    kb = await get_knowledge_base()
    print("✅ Connected\n")
    
    # Process each PDF
    results = []
    total_chunks = 0
    successful = 0
    failed = 0
    
    for i, pdf_path in enumerate(pdf_files, 1):
        print(f"[{i}/{len(pdf_files)}] Processing: {os.path.basename(pdf_path)}")
        
        result = await upload_pdf_to_unified_db(pdf_path, kb, category)
        results.append(result)
        
        if result["success"]:
            print(f"  ✅ Success: {result['chunks']} chunks from {result.get('pages', '?')} pages\n")
            total_chunks += result['chunks']
            successful += 1
        else:
            print(f"  ❌ Failed: {result['error']}\n")
            failed += 1
    
    # Close connection
    await kb.close()
    
    # Summary
    print("=" * 70)
    print("UPLOAD SUMMARY")
    print("=" * 70)
    print(f"✅ Successful: {successful}/{len(pdf_files)}")
    print(f"❌ Failed: {failed}/{len(pdf_files)}")
    print(f"📊 Total chunks uploaded: {total_chunks}")
    
    if failed > 0:
        print("\nFailed files:")
        for result in results:
            if not result["success"]:
                print(f"  • {result['filename']}: {result['error']}")
    
    if successful > 0:
        print("\n🎉 PDF content successfully uploaded to unified database!")
        print("\nYour AI can now use this content for:")
        print("  • Evidence-based recommendations")
        print("  • Clinical knowledge retrieval")
        print("  • Patient education")
        print("\n💡 Test with: python test_comprehensive_profile.py")


async def main():
    """Main upload process"""
    
    # Default directory
    utils_dir = os.path.dirname(os.path.abspath(__file__))
    default_dir = os.path.join(utils_dir, "utils", "data", "clinical_pdfs")
    
    # Parse arguments
    if len(sys.argv) < 2:
        if os.path.exists(default_dir) and glob.glob(os.path.join(default_dir, "*.pdf")):
            print("ℹ️  No path specified, using default: utils/data/clinical_pdfs/")
            path = default_dir
        else:
            print("Usage: python upload_pdfs_to_unified_db.py <directory_or_pdf_file> [category]")
            print("\nExamples:")
            print('  python upload_pdfs_to_unified_db.py "data/clinical_pdfs/"')
            print('  python upload_pdfs_to_unified_db.py "path/to/document.pdf"')
            print('  python upload_pdfs_to_unified_db.py "data/pdfs/" "clinical_evidence"')
            print("\nCategories:")
            print("  • clinical_evidence (default) - Clinical research and guidelines")
            print("  • treatment - Treatment protocols and guidelines")
            print("  • education - Patient education materials")
            print(f"\n💡 Tip: Place your PDF files in: {default_dir}")
            return 1
    else:
        path = sys.argv[1]
    
    # Get category
    category = sys.argv[2] if len(sys.argv) > 2 else "clinical_evidence"
    
    # Validate path
    if not os.path.exists(path):
        print(f"❌ Path not found: {path}")
        return 1
    
    # Upload PDFs
    try:
        await upload_pdfs_from_directory(path, category)
        return 0
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
