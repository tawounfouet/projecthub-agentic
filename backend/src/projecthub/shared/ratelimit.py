"""Limitation des échecs (connexion, et plus tard autres actions sensibles).

Compte les **échecs** par clé sur une fenêtre glissante ; au-delà du maximum, l'action est
refusée (`429 rate_limited`) jusqu'à ce que les plus anciens échecs sortent de la fenêtre.

Stockage en mémoire, propre au processus : suffisant tant qu'il n'y a qu'un processus web
(N0). Avec plusieurs processus, il faudra un stockage partagé (PostgreSQL ou Redis).
"""

from collections import defaultdict, deque
from datetime import datetime, timedelta

from projecthub.shared.clock import Clock
from projecthub.shared.errors import RateLimitedError


class FailureLimiter:
    def __init__(self, *, max_failures: int, window: timedelta, clock: Clock) -> None:
        self._max = max_failures
        self._window = window
        self._clock = clock
        self._failures: dict[str, deque[datetime]] = defaultdict(deque)

    def _prune(self, key: str) -> deque[datetime]:
        failures = self._failures[key]
        horizon = self._clock.now() - self._window
        while failures and failures[0] <= horizon:
            failures.popleft()
        return failures

    def check(self, key: str) -> None:
        failures = self._prune(key)
        if len(failures) >= self._max:
            retry_after = int((failures[0] + self._window - self._clock.now()).total_seconds()) + 1
            raise RateLimitedError(
                "Trop de tentatives. Réessayez dans quelques minutes.", retry_after=retry_after
            )

    def record_failure(self, key: str) -> None:
        self._prune(key).append(self._clock.now())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
