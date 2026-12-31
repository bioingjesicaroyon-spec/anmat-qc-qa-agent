from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChunkResult:
    doc_name: str
    page: int
    text: str
    score: float

class RetrieverPort(Protocol):
    def hybrid_search(self, query: str, k: int = 5) -> list[ChunkResult]: ...
    def dense_search(self, query: str, k: int = 5) -> list[ChunkResult]: ...
