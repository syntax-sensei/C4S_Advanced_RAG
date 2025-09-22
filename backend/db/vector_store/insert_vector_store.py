import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from dotenv import load_dotenv

load_dotenv() 

embeddings = OpenAIEmbeddings(model="text-embedding-3-large")

web_file = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\data\cache\webpage\motherson_site.json"
pdf_file = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\data\cache\pdf\mswil_pdf.json"

text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

def load_and_split_pdf_cache(pdf_file):

    with open(pdf_file, "r", encoding="utf-8") as f:
        import json
        data = json.load(f)

    # Process each entry in the PDF data
    for entry in data:
        # Process text field with chunking if it exists
        if entry.get("text"):
            chunks = text_splitter.split_text(entry["text"])
            # Yield each text chunk with metadata
            for i, chunk in enumerate(chunks):
                yield {
                    "text": chunk,
                    "source": entry.get("file_path", "unknown"),
                    "page_number": entry.get("page_number", None),
                    "chunk_index": i,
                    "chunk_type": "text",
                    "id": entry.get("id", "unknown")
                }
        
        # Process tables field without chunking (1 table = 1 chunk)
        # Only process if tables field exists and contains data
        if "tables" in entry and entry["tables"] and len(entry["tables"]) > 0:
            for i, table in enumerate(entry["tables"]):
                yield {
                    "text": str(table),  # Convert table to string for embedding
                    "source": entry.get("file_path", "unknown"),
                    "page_number": entry.get("page_number", None),
                    "table_index": i,
                    "chunk_type": "table",
                    "id": entry.get("id", "unknown")
                }

def load_and_split_web_cache(web_file):

    with open(web_file, "r", encoding="utf-8") as f:
        import json
        data = json.load(f)

    # Process each entry in the web data
    for entry in data:
        # Process text field with chunking if it exists
        if entry.get("text"):
            chunks = text_splitter.split_text(entry["text"])
            # Yield each text chunk with metadata
            for i, chunk in enumerate(chunks):
                yield {
                    "text": chunk,
                    "source": entry.get("url", "unknown"),
                    "chunk_index": i,
                    "chunk_type": "text",
                    "id": entry.get("id", "unknown")
                }
        
        # Note: Web cache doesn't have tables field so we don't process tables here

def get_all_chunks():
    """Get all chunks from both PDF and web cache files."""
    for chunk in load_and_split_pdf_cache(pdf_file):
        yield chunk
    for chunk in load_and_split_web_cache(web_file):
        yield chunk

def initialize_qdrant():
    """Initialize Qdrant and load all chunks."""
    url = "http://localhost:6333/"
    
    # Collect all chunks
    all_chunks = list(get_all_chunks())
    
    print(f"Collected {len(all_chunks)} chunks for embedding and storage")
    
    # Convert chunks to Document objects for Qdrant
    from langchain_core.documents import Document
    docs = [
        Document(
            page_content=chunk["text"],
            metadata={
                "source": chunk["source"],
                "chunk_type": chunk.get("chunk_type", "text"),
                "id": chunk.get("id", "unknown"),
                "page_number": chunk.get("page_number"),
                "chunk_index": chunk.get("chunk_index"),
                "table_index": chunk.get("table_index")
            }
        )
        for chunk in all_chunks
    ]
    
    # Create and return the Qdrant vector store
    qdrant = QdrantVectorStore.from_documents(
        docs,
        embeddings,
        url=url,
        prefer_grpc=True,
        collection_name="C4S",
    )
    
    return qdrant, all_chunks

if __name__ == "__main__":
    print("Starting the embedding process...")
    
    # Initialize Qdrant and load all chunks
    qdrant, all_chunks = initialize_qdrant()
    
    # Count statistics
    total_chunks = len(all_chunks)
    text_chunks = sum(1 for chunk in all_chunks if chunk.get("chunk_type") == "text")
    pdf_table_chunks = sum(1 for chunk in all_chunks if chunk.get("chunk_type") == "table" and "file_path" in chunk.get("source", ""))
    
    # Print summary information
    print(f"\nEmbedding Summary:")
    print(f"Total chunks processed: {total_chunks}")
    print(f"Text chunks: {text_chunks}")
    print(f"PDF table chunks: {pdf_table_chunks}")
    print(f"Note: Web cache does not contain tables field")
    print(f"\nAll chunks successfully embedded and stored in Qdrant collection 'C4S'")
    