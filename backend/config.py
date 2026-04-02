"""Configuration models for runtime and resolver behavior."""

from dataclasses import dataclass

from constants import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_INTER_BATCH_DELAY_SECONDS,
    DEFAULT_MAX_WORKERS,
    DEFAULT_RESOLVER_LIFETIME_SECONDS,
    DEFAULT_RESOLVER_TIMEOUT_SECONDS,
)


@dataclass(frozen=True)
class ResolverConfig:
    """Configuration values used by DNS resolver instances.

    Attributes:
        timeout_seconds: Per-resolver timeout.
        lifetime_seconds: Per-query lifetime bound for a resolver.
    """

    timeout_seconds: float = DEFAULT_RESOLVER_TIMEOUT_SECONDS
    lifetime_seconds: float = DEFAULT_RESOLVER_LIFETIME_SECONDS


@dataclass(frozen=True)
class ParallelProcessingConfig:
    """Configuration values for threaded domain processing.

    Attributes:
        max_workers: Number of worker threads.
        batch_size: Optional per-batch size, 0 means all items in one batch.
        inter_batch_delay_seconds: Sleep duration between batches.
    """

    max_workers: int = DEFAULT_MAX_WORKERS
    batch_size: int = DEFAULT_BATCH_SIZE
    inter_batch_delay_seconds: float = DEFAULT_INTER_BATCH_DELAY_SECONDS
