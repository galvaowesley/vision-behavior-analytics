"""In-memory face gallery shared across sessions.

Enrollment (REST) and recognition (live/video/photo) reference the same
process-wide gallery, so an enrolled person is recognized everywhere.
"""

from __future__ import annotations

import threading

import numpy as np


class Gallery:
    """Maps a person's name to one or more L2-normalized ArcFace embeddings."""

    def __init__(self):
        self._lock = threading.Lock()
        self._people: dict[str, list[np.ndarray]] = {}

    def enroll(self, name: str, embedding: np.ndarray) -> None:
        """Adds an embedding for ``name`` to the gallery."""
        with self._lock:
            self._people.setdefault(name, []).append(embedding)

    def remove(self, name: str) -> bool:
        """Removes a person; returns True if they existed."""
        with self._lock:
            return self._people.pop(name, None) is not None

    def names(self) -> list[str]:
        """Returns the enrolled names."""
        with self._lock:
            return sorted(self._people)

    def is_empty(self) -> bool:
        with self._lock:
            return not self._people

    def identify(self, embedding: np.ndarray, threshold: float) -> tuple[str | None, float]:
        """Finds the best matching name by cosine similarity.

        Args:
            embedding: Query embedding (L2-normalized).
            threshold: Minimum cosine similarity to count as a match.

        Returns:
            ``(name, similarity)``; ``name`` is None when below threshold.
        """
        with self._lock:
            best_name, best_sim = None, -1.0
            for name, embeddings in self._people.items():
                sim = max(float(np.dot(embedding, e)) for e in embeddings)
                if sim > best_sim:
                    best_name, best_sim = name, sim
        if best_name is None:
            return None, 0.0
        return (best_name if best_sim >= threshold else None), best_sim


_gallery = Gallery()


def get_gallery() -> Gallery:
    """Returns the process-wide gallery singleton."""
    return _gallery
