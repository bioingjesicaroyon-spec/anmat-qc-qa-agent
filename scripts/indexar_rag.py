import pickle
from pathlib import Path

from pypdf import PdfReader
from rank_bm25 import BM25Okapi


def extraer_paginas(pdf_path: str) -> list[dict]:
    reader = PdfReader(pdf_path)
    docs = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            docs.append({"doc_name": Path(pdf_path).name, "page": idx, "text": text})
    return docs

def chunkear(paginas: list[dict], chunk_size: int = 900, overlap: int = 150) -> list[dict]:
    chunks = []
    step = max(1, chunk_size - overlap)
    for p in paginas:
        text = p["text"]
        for i in range(0, len(text), step):
            piece = text[i:i + chunk_size].strip()
            if piece:
                chunks.append({"doc_name": p["doc_name"], "page": p["page"], "text": piece})
    return chunks

def main(pdf_path: str = "data/documentos/anexo_6892007_1.pdf", out_dir: str = "data/indices"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    chunks = chunkear(extraer_paginas(pdf_path))
    tokenized = [c["text"].lower().split() for c in chunks]
    bm25 = BM25Okapi(tokenized)
    with open(out / "bm25_chunks.pkl", "wb") as f:
        pickle.dump({"chunks": chunks, "bm25": bm25}, f)
    print(f"OK: {len(chunks)} chunks indexados para BM25 en {out}")

if __name__ == "__main__":
    main()
