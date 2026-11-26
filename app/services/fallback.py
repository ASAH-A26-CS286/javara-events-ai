"""Provider fallback chain with a shared deadline.

Each step is one provider attempt. A step that raises or runs out of time
moves the chain to the next step; the final step is local and always
answers (caption template, default background), so quota errors and
timeouts never surface to the back-end as errors.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Step[T]:
    name: str  # reported as model_used when this step wins
    run: Callable[[], Awaitable[T]]
    timeout: float  # seconds; also capped by what is left of the deadline


@dataclass(frozen=True)
class FallbackResult[T]:
    value: T
    model_used: str
    fallback_used: bool


async def run_with_fallback[T](
    op: str,
    steps: Sequence[Step[T]],
    final: Callable[[], T],
    final_name: str,
    deadline: float,
) -> FallbackResult[T]:
    """Try each step in order within `deadline` seconds, then `final`."""
    loop = asyncio.get_running_loop()
    ends_at = loop.time() + deadline

    for level, step in enumerate(steps):
        remaining = ends_at - loop.time()
        if remaining <= 0:
            logger.warning(
                "%s: deadline reached, skipping %s",
                op,
                step.name,
                extra={"op": op, "provider": step.name, "outcome": "skipped"},
            )
            break

        started = time.perf_counter()
        try:
            async with asyncio.timeout(min(step.timeout, remaining)):
                value = await step.run()
        # Deliberately broad: any provider failure (SDK error, bad output,
        # timeout) must fall through to the next step, never become a 500 (§2.0b).
        except Exception as exc:  # noqa: BLE001
            reason = "timeout" if isinstance(exc, TimeoutError) else str(exc)
            logger.warning(
                "%s: %s failed: %s",
                op,
                step.name,
                reason,
                extra={
                    "op": op,
                    "provider": step.name,
                    "outcome": "failed",
                    "reason": reason,
                    "error_type": type(exc).__name__,
                    "step_latency_ms": _elapsed_ms(started),
                },
            )
            continue

        logger.info(
            "%s: %s succeeded",
            op,
            step.name,
            extra={
                "op": op,
                "provider": step.name,
                "outcome": "success",
                "fallback_level": level,
                "step_latency_ms": _elapsed_ms(started),
            },
        )
        return FallbackResult(value, step.name, fallback_used=level > 0)

    logger.warning(
        "%s: all providers failed, using %s",
        op,
        final_name,
        extra={"op": op, "provider": final_name, "outcome": "final_fallback"},
    )
    return FallbackResult(final(), final_name, fallback_used=True)


def _elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)
