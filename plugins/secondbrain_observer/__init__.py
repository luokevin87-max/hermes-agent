from __future__ import annotations

from typing import Any

from hermes_constants import get_hermes_home
from hermes_cli.config import cfg_get, load_config
from plugins.memory.secondbrain.costs import SecondBrainCostStore
from plugins.memory.secondbrain.store import SecondBrainStore
from plugins.memory.secondbrain.trace import SecondBrainTraceStore


def _secondbrain_enabled() -> bool:
    try:
        cfg = load_config()
        return str(cfg_get(cfg, "memory", "provider", default="")).strip() == "secondbrain"
    except Exception:
        return False


def _store() -> SecondBrainStore:
    store = SecondBrainStore(get_hermes_home())
    store.init_tree()
    return store


def on_post_api_request(**kwargs: Any) -> None:
    if not _secondbrain_enabled():
        return
    store = _store()
    usage = kwargs.get("usage") if isinstance(kwargs.get("usage"), dict) else {}
    SecondBrainTraceStore(store).record_api_event(
        event_type="api_success",
        session_id=str(kwargs.get("session_id") or ""),
        api_request_id=str(kwargs.get("api_request_id") or ""),
        model=str(kwargs.get("model") or ""),
        provider=str(kwargs.get("provider") or ""),
        duration_s=float(kwargs.get("api_duration") or 0),
        status="success",
        usage=usage,
    )
    SecondBrainCostStore(store).record_usage(
        session_id=str(kwargs.get("session_id") or ""),
        model=str(kwargs.get("model") or ""),
        provider=str(kwargs.get("provider") or ""),
        duration_s=float(kwargs.get("api_duration") or 0),
        usage=usage,
    )


def on_api_request_error(**kwargs: Any) -> None:
    if not _secondbrain_enabled():
        return
    error = kwargs.get("error") if isinstance(kwargs.get("error"), dict) else {}
    SecondBrainTraceStore(_store()).record_api_event(
        event_type="api_error",
        session_id=str(kwargs.get("session_id") or ""),
        api_request_id=str(kwargs.get("api_request_id") or ""),
        model=str(kwargs.get("model") or ""),
        provider=str(kwargs.get("provider") or ""),
        duration_s=float(kwargs.get("api_duration") or 0),
        status="error",
        usage={},
        error_type=str(error.get("type") or ""),
        error_message=str(error.get("message") or ""),
    )


def on_post_llm_call(**kwargs: Any) -> None:
    return None


def register(ctx) -> None:
    ctx.register_hook("post_api_request", on_post_api_request)
    ctx.register_hook("api_request_error", on_api_request_error)
    ctx.register_hook("post_llm_call", on_post_llm_call)
