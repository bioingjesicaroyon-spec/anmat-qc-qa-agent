import argparse
import json
import pickle
import re
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from rank_bm25 import BM25Okapi


def _limpiar_texto(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "")).strip()


def extraer_paginas(pdf_path: Path) -> list[dict]:
    reader = PdfReader(str(pdf_path))
    paginas = []
    for idx, page in enumerate(reader.pages, start=1):
        texto = _limpiar_texto(page.extract_text() or "")
        if texto:
            paginas.append(
                {
                    "doc_name": pdf_path.name,
                    "page": idx,
                    "text": texto,
                }
            )
    return paginas


def chunkear_paginas(
    paginas: list[dict],
    chunk_size: int = 900,
    overlap: int = 150,
) -> list[dict]:
    step = max(1, chunk_size - overlap)
    chunks = []
    chunk_counter = 0

    for pag in paginas:
        texto = pag["text"]
        for start in range(0, len(texto), step):
            fragmento = texto[start : start + chunk_size].strip()
            if not fragmento:
                continue
            chunk_counter += 1
            chunks.append(
                {
                    "chunk_id": f"{pag['doc_name']}:p{pag['page']}:c{chunk_counter}",
                    "doc_name": pag["doc_name"],
                    "page": pag["page"],
                    "text": fragmento,
                }
            )
    return chunks


def construir_indice_denso(chunks: list[dict], model_name: str) -> np.ndarray:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    textos = [c["text"] for c in chunks]
    emb = model.encode(
        textos,
        batch_size=32,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return np.asarray(emb, dtype=np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexador RAG híbrido (BM25 + Denso) con citas.")
    parser.add_argument(
        "--pdf",
        default="data/documentos/anexo_6892007_1.pdf",
        help="Ruta al PDF normativo",
    )
    parser.add_argument(
        "--out-dir",
        default="data/indices",
        help="Directorio de salida para índices",
    )
    parser.add_argument(
        "--embedding-model",
        default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        help="Modelo denso multilingüe para embeddings",
    )
    parser.add_argument("--chunk-size", type=int, default=900)
    parser.add_argument("--overlap", type=int, default=150)
    parser.add_argument("--skip-dense", action="store_true", help="Genera solo BM25")
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        raise FileNotFoundError(f"No se encontró el PDF: {pdf_path}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    paginas = extraer_paginas(pdf_path)
    chunks = chunkear_paginas(paginas, chunk_size=args.chunk_size, overlap=args.overlap)
    if not chunks:
        raise RuntimeError("No se pudieron extraer chunks con texto del PDF.")

    # 1. Índice léxico BM25
    tokenized = [c["text"].lower().split() for c in chunks]
    bm25 = BM25Okapi(tokenized)
    with open(out_dir / "bm25_chunks.pkl", "wb") as f:
        pickle.dump({"chunks": chunks, "bm25": bm25}, f)

    # 2. Metadatos para citas y trazabilidad
    with open(out_dir / "chunks_meta.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    # 3. Índice denso normalizado (coseno = producto punto)
    dense_count = 0
    if not args.skip_dense:
        embeddings = construir_indice_denso(chunks, args.embedding_model)
        np.save(out_dir / "dense_embeddings.npy", embeddings)
        dense_count = embeddings.shape[0]

    print(
        f"OK: {len(chunks)} chunks | BM25 listo | Denso: {dense_count} vectores | salida: {out_dir}"
    )


if __name__ == "__main__":
    main()
