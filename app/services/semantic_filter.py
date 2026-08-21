"""Semantic relevance gate: cosine similarity between a job title and the SearchProfile.

Replaces the keyword-overlap filter that required every significant query word to appear
literally in the posting. That filter was lexical, so it couldn't see that "Head of Intelligent
Automation" or "Direttore Trasformazione Digitale" describe the same job as the query — it only
saw that the letters didn't match.

Calibrated 2026-08-20 against 121 opportunities already scored 1-5 by Sonnet
(scratchpad/embed_calibration.py). Mean similarity tracked Sonnet's judgment monotonically:

    fit=3  ->  0.672      fit=2  ->  0.470      fit=1  ->  0.269

Titles score better than title+description (separation +0.40 vs +0.31): descriptions dilute
the signal, since a posting can mention a domain in passing without being about it.

**Fails open, never closed.** If embedding is unavailable the run reports an error and lets
everything through to scoring rather than silently discarding it — over-spending is recoverable,
silently dropping the one good opportunity is not (project rule: never drop without a trace).
"""

from dataclasses import dataclass

from app.config import settings
from app.models import SearchProfile
from app.services import embeddings


@dataclass
class RelevanceResult:
    scores: list[float]
    vectors: list[list[float] | None]
    error: str | None = None

    @property
    def failed_open(self) -> bool:
        return self.error is not None


def score_titles(profile: SearchProfile, titles: list[str]) -> RelevanceResult:
    """Cosine similarity of each title against the profile. Fails open on any error."""
    if not titles:
        return RelevanceResult(scores=[], vectors=[])

    if not profile.profile_embedding:
        return RelevanceResult(
            scores=[1.0] * len(titles),
            vectors=[None] * len(titles),
            error="Search profile has no embedding — relevance filtering skipped.",
        )

    try:
        vectors = embeddings.embed(titles)
    except Exception as e:
        return RelevanceResult(
            scores=[1.0] * len(titles),
            vectors=[None] * len(titles),
            error=f"Embedding unavailable, relevance filtering skipped: {e}",
        )

    scores = [embeddings.cosine(profile.profile_embedding, v) for v in vectors]
    return RelevanceResult(scores=scores, vectors=vectors)


def passes(score: float) -> bool:
    return score >= settings.relevance_threshold
