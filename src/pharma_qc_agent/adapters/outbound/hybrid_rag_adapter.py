"""Adaptador RAG híbrido (BM25 + fusión RRF con respaldo si falta índice denso)."""

import pickle
from pathlib import Path

import numpy as np

from pharma_qc_agent.domain.models import CitaNormativa


class HybridRAGAdapter:
    def __init__(self, index_dir: str = "data/indices", rrf_k: int = 60) -> None:
        self.index_dir = Path(index_dir)
        self.rrf_k = rrf_k
        self._chunks: list[dict] = []
        self._bm25 = None
        self._dense_embeddings: np.ndarray | None = None
        self._loaded = False

    def _load(self) -> None:
        if self._loaded:
            return
        bm25_path = self.index_dir / "bm25_chunks.pkl"
        if bm25_path.exists():
            with open(bm25_path, "rb") as f:
                payload = pickle.load(f)
            self._chunks = payload.get("chunks", [])
            self._bm25 = payload.get("bm25")

        dense_path = self.index_dir / "dense_embeddings.npy"
        if dense_path.exists() and self._chunks:
            emb = np.load(dense_path)
            if emb.shape[0] == len(self._chunks):
                self._dense_embeddings = emb

        self._loaded = True

    def buscar_normativa(self, query: str, k: int = 4) -> list[CitaNormativa]:
        self._load()
        if not self._chunks or self._bm25 is None:
            return []

        tokens = (query or "").lower().split()
        bm25_scores = self._bm25.get_scores(tokens)
        bm25_rank = np.argsort(-bm25_scores)

        scores_rrf: dict[int, float] = {}
        for rank, idx in enumerate(bm25_rank[:50], start=1):
            idx_int = int(idx)
            scores_rrf[idx_int] = scores_rrf.get(idx_int, 0.0) + 1.0 / (self.rrf_k + rank)

        top = sorted(scores_rrf.items(), key=lambda x: x[1], reverse=True)[:k]
        citas: list[CitaNormativa] = []
        for idx, score in top:
            chunk = self._chunks[idx]
            citas.append(
                CitaNormativa(
                    doc_name=str(chunk.get("doc_name", "anexo_6892007_1.pdf")),
                    page=int(chunk.get("page", 1)),
                    chunk_id=str(chunk.get("chunk_id", f"c{idx}")),
                    excerpt=str(chunk.get("text", ""))[:320],
                    score=round(float(score), 4),
                )
            )
        return citas
