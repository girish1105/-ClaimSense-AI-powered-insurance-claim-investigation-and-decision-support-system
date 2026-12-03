import math
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PolicyChunk:
    source: str
    section: str
    text: str


@dataclass(frozen=True)
class PolicySearchResult:
    chunk: PolicyChunk
    score: float


class PolicyKnowledgeBase:

    STOP_WORDS = {
        "a",
        "an",
        "and",
        "are",
        "for",
        "from",
        "in",
        "is",
        "of",
        "or",
        "the",
        "to",
        "under",
    }

    def __init__(
        self,
        knowledge_base_folder=None,
        minimum_score=0.08,
    ):
        if knowledge_base_folder is None:
            project_root = Path(__file__).resolve().parents[2]
            knowledge_base_folder = (
                project_root / "knowledge_base"
            )

        self.knowledge_base_folder = Path(
            knowledge_base_folder
        )
        self.minimum_score = minimum_score
        self.chunks = self._load_chunks()
        self.document_frequency = self._build_document_frequency()
        self._chunk_vectors = [
            self._tfidf_vector(chunk.text)
            for chunk in self.chunks
        ]

    def _load_chunks(self) -> list[PolicyChunk]:
        chunks = []

        if not self.knowledge_base_folder.exists():
            return chunks

        for path in sorted(
            self.knowledge_base_folder.glob("*.txt")
        ):
            text = path.read_text(
                encoding="utf-8",
            ).strip()
            paragraphs = [
                paragraph.strip()
                for paragraph in re.split(
                    r"\n\s*\n",
                    text,
                )
                if paragraph.strip()
            ]

            for index, paragraph in enumerate(paragraphs):
                section_name = (
                    paragraphs[0].strip()
                    if index == 0
                    else f"Section {index}"
                )
                chunks.append(
                    PolicyChunk(
                        source=path.name,
                        section=section_name,
                        text=paragraph,
                    )
                )

        return chunks

    def _tokens(self, text: str) -> list[str]:
        tokens = re.findall(
            r"[a-z0-9]+",
            text.lower(),
        )
        return [
            token
            for token in tokens
            if token not in self.STOP_WORDS
        ]

    def _term_frequencies(
        self,
        text: str,
    ) -> dict[str, float]:
        terms = self._tokens(text)
        frequencies = {}

        for term in terms:
            frequencies[term] = (
                frequencies.get(term, 0.0) + 1.0
            )

        if not terms:
            return frequencies

        return {
            term: count / len(terms)
            for term, count in frequencies.items()
        }

    def _build_document_frequency(
        self,
    ) -> dict[str, float]:
        document_frequency = {}

        for chunk in self.chunks:
            for term in set(self._tokens(chunk.text)):
                document_frequency[term] = (
                    document_frequency.get(term, 0.0)
                    + 1.0
                )

        return document_frequency

    def _tfidf_vector(
        self,
        text: str,
    ) -> dict[str, float]:
        frequencies = self._term_frequencies(text)
        document_count = max(len(self.chunks), 1)
        vector = {}

        for term, frequency in frequencies.items():
            document_frequency = (
                self.document_frequency.get(term, 0.0)
            )
            inverse_document_frequency = math.log(
                (document_count + 1.0)
                / (document_frequency + 1.0)
            ) + 1.0
            vector[term] = (
                frequency * inverse_document_frequency
            )

        return vector

    def _cosine_similarity(
        self,
        left: dict[str, float],
        right: dict[str, float],
    ) -> float:
        dot_product = sum(
            left.get(term, 0.0) * weight
            for term, weight in right.items()
        )
        left_length = math.sqrt(
            sum(weight * weight for weight in left.values())
        )
        right_length = math.sqrt(
            sum(weight * weight for weight in right.values())
        )

        if left_length == 0 or right_length == 0:
            return 0.0

        return dot_product / (
            left_length * right_length
        )

    def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> list[PolicySearchResult]:
        if not query.strip():
            return []

        query_vector = self._tfidf_vector(query)
        results = [
            PolicySearchResult(
                chunk=chunk,
                score=self._cosine_similarity(
                    query_vector,
                    chunk_vector,
                ),
            )
            for chunk, chunk_vector in zip(
                self.chunks,
                self._chunk_vectors,
            )
        ]
        results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        relevant = [
            result
            for result in results
            if result.score >= self.minimum_score
        ]
        return relevant[:top_k]

    def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
    ) -> tuple[str, list[str]]:
        results = self.search(
            query,
            top_k=top_k,
        )

        if not results:
            return (
                "No sufficient policy information was found "
                "in the available knowledge base.",
                [],
            )

        context_parts = []
        references = []

        for result in results:
            context_parts.append(
                f"[{result.chunk.source} | "
                f"{result.chunk.section}]\n"
                f"{result.chunk.text}"
            )
            reference = (
                f"{result.chunk.source}:"
                f"{result.chunk.section}"
            )
            if reference not in references:
                references.append(reference)

        return "\n\n".join(context_parts), references
