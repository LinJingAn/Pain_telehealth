#!/usr/bin/env python3
"""
Batch loader for multiple clinical PDF documents
Usage: python load_all_clinical_pdfs.py <directory_with_pdfs>
"""

import sys
import os
import glob

# Add the backend directory to the path (must be before app imports)
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.utils.pdf_loader import extract_pdf_pages  # noqa: E402
from app.utils.chunker import chunk_text  # noqa: E402
from app.llm.embeddings import embed_texts  # noqa: E402
from app.core.supabase_client import get_supabase_admin_client  # noqa: E402
from app.core.config import settings  # noqa: E402

def load_clinical_pdf(pdf_path: str, use_openai: bool = True) -> dict:
    """
    Load a single clinical PDF into knowledge base using Supabase
    
    Returns:
        dict with stats (chunks, pages, success)
    """
    filename = os.path.basename(pdf_path)
    
    try:
        # Extract pages from PDF
        with open(pdf_path, 'rb') as f:
            pages = extract_pdf_pages(f)
        
        if not pages:
            return {'filename': filename, 'success': False, 'error': 'No pages extracted', 'chunks': 0}
        
        # Process each page
        all_chunks = []
        
        for page_no, text in pages:
            if not text.strip():
                continue
                
            # Chunk the text
            chunks = chunk_text(text, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
            
            for idx, chunk in enumerate(chunks):
                all_chunks.append({
                    'page_no': page_no,
                    'chunk_index': idx,
                    'content': chunk
                })
        
        if not all_chunks:
            return {'filename': filename, 'success': False, 'error': 'No chunks created', 'chunks': 0}
        
        # Generate embeddings using OpenAI with smaller batches for stability
        if use_openai and settings.openai_api_key:
            try:
                texts = [chunk['content'] for chunk in all_chunks]
                # Use smaller batch size and more retries for network stability
                embeddings = embed_texts(texts, batch_size=16, max_retries=8, base_delay_seconds=2.0)
            except Exception as e:
                return {
                    'filename': filename,
                    'success': False,
                    'error': f'Embedding generation failed: {str(e)}',
                    'chunks': 0
                }
        else:
            return {
                'filename': filename,
                'success': False,
                'error': 'OpenAI API key not configured',
                'chunks': 0
            }
        
        # Insert into Supabase clinical_kb table
        supabase = get_supabase_admin_client()
        inserted = 0
        
        for chunk, embedding in zip(all_chunks, embeddings):
            # Insert matching the schema: title, source_path, page_no, chunk_index, content, embedding, meta
            supabase.table('clinical_kb').insert({
                'title': filename,
                'source_path': pdf_path,
                'page_no': chunk['page_no'],
                'chunk_index': chunk['chunk_index'],
                'content': chunk['content'],
                'embedding': embedding,
                'meta': {
                    'source': filename,
                    'total_chunks': len(all_chunks)
                }
            }).execute()
            inserted += 1
        
        return {
            'filename': filename,
            'success': True,
            'pages': len(pages),
            'chunks': inserted,
            'error': None
        }
        
    except Exception as e:
        return {
            'filename': filename,
            'success': False,
            'error': str(e),
            'chunks': 0
        }

def load_all_pdfs(directory: str, use_openai: bool = True, clear_existing: bool = False):
    """
    Load all PDF files from a directory into Supabase
    
    Args:
        directory: Directory containing PDF files
        use_openai: Use OpenAI API for embeddings
        clear_existing: Clear existing clinical_kb before loading
    """
    # Find all PDF files
    pdf_files = []
    if os.path.isfile(directory) and directory.endswith('.pdf'):
        # Single file provided
        pdf_files = [directory]
        directory = os.path.dirname(directory) or '.'
    else:
        # Directory provided
        pdf_files = glob.glob(os.path.join(directory, '*.pdf'))
    
    if not pdf_files:
        print(f"ERROR No PDF files found in: {directory}")
        return
    
    print("Hospital Clinical Knowledge Base Batch Loader (Supabase)")
    print("=" * 70)
    print(f"Folder Directory: {directory}")
    print(f"File Found {len(pdf_files)} PDF files")
    print()
    
    # Clear existing data if requested
    if clear_existing:
        print("Clearing existing clinical knowledge base...")
        supabase = get_supabase_admin_client()
        try:
            supabase.table('clinical_kb').delete().neq('id', 0).execute()
            print("   OK Cleared\n")
        except Exception as e:
            print(f"   WARNING Could not clear: {e}\n")
    
    # Check OpenAI API key
    if not use_openai or not settings.openai_api_key:
        print("ERROR OpenAI API key not configured!")
        print("Please set OPENAI_API_KEY in your .env file")
        return
    else:
        print("AI Using OpenAI API for embeddings\n")
    
    # Process each PDF
    results = []
    total_chunks = 0
    successful = 0
    failed = 0
    
    for i, pdf_path in enumerate(pdf_files, 1):
        print(f"[{i}/{len(pdf_files)}] Processing: {os.path.basename(pdf_path)}")
        
        result = load_clinical_pdf(pdf_path, use_openai=use_openai)
        results.append(result)
        
        if result['success']:
            print(f"   SUCCESS Success: {result['chunks']} chunks from {result.get('pages', '?')} pages")
            total_chunks += result['chunks']
            successful += 1
        else:
            print(f"   ERROR Failed: {result['error']}")
            failed += 1
        print()
    
    # Summary
    print("=" * 70)
    print("SUMMARY SUMMARY")
    print("=" * 70)
    print(f"SUCCESS Successful: {successful}/{len(pdf_files)}")
    print(f"ERROR Failed: {failed}/{len(pdf_files)}")
    print(f"📚 Total chunks loaded: {total_chunks}")
    print()
    
    if failed > 0:
        print("Failed files:")
        for result in results:
            if not result['success']:
                print(f"  • {result['filename']}: {result['error']}")
        print()
    
    if successful > 0:
        print("DONE Knowledge base is ready!")
        print("\nCards Your AI can now answer questions about:")
        print("   • Chronic pain conditions")
        print("   • Symptoms and diagnosis")
        print("   • Treatment options")
        print("   • Patient management")
        print("\n🧪 Test with questions like:")
        print('   "What is chronic post-traumatic pain?"')
        print('   "How is fibromyalgia treated?"')
        print('   "What causes neuropathic pain?"')

def main():
    # Default to data/clinical_pdfs if no argument provided
    utils_dir = os.path.dirname(os.path.abspath(__file__))
    default_dir = os.path.join(utils_dir, "data", "clinical_pdfs")
    
    if len(sys.argv) < 2:
        # Check if default directory has PDFs
        if os.path.exists(default_dir) and glob.glob(os.path.join(default_dir, '*.pdf')):
            print("Folder No path specified, using default: data/clinical_pdfs/")
            path = default_dir
        else:
            print("Usage: python load_all_clinical_pdfs.py <directory_or_pdf_file>")
            print("\nExamples:")
            print('  python load_all_clinical_pdfs.py "data/clinical_pdfs/"')
            print('  python load_all_clinical_pdfs.py "path/to/single_document.pdf"')
            print('  python load_all_clinical_pdfs.py  # Uses data/clinical_pdfs/ by default')
            print("\nOptions:")
            print("  Add --clear to clear existing knowledge base before loading")
            print(f"\n💡 Tip: Place your PDF files in: {default_dir}")
            return 1
    else:
        path = sys.argv[1]
    
    clear_existing = '--clear' in sys.argv
    
    if not os.path.exists(path):
        print(f"ERROR Path not found: {path}")
        return 1
    
    try:
        load_all_pdfs(path, use_openai=True, clear_existing=clear_existing)
        return 0
    except Exception as e:
        print(f"\nERROR Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())

