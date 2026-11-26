import asyncio

import pytest

from app.services.fallback import Step, run_with_fallback

pytestmark = pytest.mark.asyncio


def _ok(value):
    async def run():
        return value

    return run


def _fail(message="boom"):
    async def run():
        raise RuntimeError(message)

    return run


def _slow(seconds):
    async def run():
        await asyncio.sleep(seconds)
        return "too late"

    return run


async def test_first_step_wins():
    result = await run_with_fallback(
        "t",
        [Step("primary", _ok("a"), 1), Step("backup", _ok("b"), 1)],
        final=lambda: "final",
        final_name="template",
        deadline=5,
    )
    assert (result.value, result.model_used, result.fallback_used) == (
        "a",
        "primary",
        False,
    )


async def test_failed_step_moves_to_next():
    result = await run_with_fallback(
        "t",
        [Step("primary", _fail(), 1), Step("backup", _ok("b"), 1)],
        final=lambda: "final",
        final_name="template",
        deadline=5,
    )
    assert (result.value, result.model_used, result.fallback_used) == (
        "b",
        "backup",
        True,
    )


async def test_all_failed_uses_final():
    result = await run_with_fallback(
        "t",
        [Step("primary", _fail(), 1), Step("backup", _slow(1), 0.01)],
        final=lambda: "final",
        final_name="template",
        deadline=5,
    )
    assert (result.value, result.model_used, result.fallback_used) == (
        "final",
        "template",
        True,
    )


async def test_deadline_caps_step_and_skips_the_rest():
    calls = []

    async def backup():
        calls.append("backup")
        return "b"

    result = await run_with_fallback(
        "t",
        [Step("primary", _slow(1), 10), Step("backup", backup, 10)],
        final=lambda: "final",
        final_name="template",
        deadline=0.05,
    )
    assert result.model_used == "template"
    assert calls == []


async def test_no_steps_uses_final():
    result = await run_with_fallback(
        "t", [], final=lambda: "final", final_name="template", deadline=1
    )
    assert result.model_used == "template"
