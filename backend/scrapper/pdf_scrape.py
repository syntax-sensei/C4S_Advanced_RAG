import json
from dotenv import load_dotenv
from langchain_community.document_loaders import PyMuPDFLoader
import pathlib
import datetime
import re
import os
from tqdm import tqdm


def build_pdf_cache(pdf_path: str, out_json: str):
    try:
        loader = PyMuPDFLoader(
            pdf_path,
            mode="page",
            extract_tables="markdown",
            extract_tables_settings={"strategy": "lines"}
        )
        docs = loader.lazy_load()
    except Exception as e:
        print(f"Error loading PDF: {e}")
        return
    
    pages_out = []
    file_name = os.path.basename(pdf_path)
    rel_file_path = os.path.join("cache", "pdf", file_name)
    fetched_at = datetime.datetime.now().isoformat(timespec="seconds")
    
    # regex to capture markdown tables
    isTable = re.compile(r"(?m)(^\|.*\n(?:^\|.*\n)+)")

    iterator = tqdm(docs, desc="Processing pages")

    for doc in iterator:
        page_num = doc.metadata.get("page")
        title = doc.metadata.get("title") or file_name
        text = doc.page_content

        tables = []
        clean_text = text

        # find tables and remove them from clean_text
        for m in isTable.finditer(text):
            tbl = m.group(1).strip()
            tables.append({"format": "markdown", "content": tbl})
            clean_text = clean_text.replace(tbl, "").strip()

        entry = {
            "id": f"src_{int(page_num):03d}" if page_num is not None else None,
            "type": "pdf",
            "file_path": rel_file_path,
            "page_number": page_num,
            "title": title,
            "fetched_at": fetched_at,
            "text": clean_text,   # text without tables
            "tables": tables,     # extracted tables separately
        }
        pages_out.append(entry)

    # ensure parent directory exists
    out_path = pathlib.Path(out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as f:
        json.dump(pages_out, f, ensure_ascii=False, indent=2)

    print(f"Wrote JSON cache to {out_json}")


if __name__ == "__main__":
    pdf = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\data\MSWIL-AR-2023-24.pdf"
    out = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\data\cache\pdf\mswil_pdf.json"
    build_pdf_cache(pdf, out)
