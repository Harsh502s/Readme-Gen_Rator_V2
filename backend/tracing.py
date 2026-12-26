"""Optional Langfuse tracing: a no-op unless both Langfuse keys are set."""
import os
from contextlib import contextmanager


def _client():
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return None
    from langfuse import get_client  # imported only when tracing is on, to keep memory low

    return get_client()


@contextmanager
def observe(name: str, as_type: str = "span", **fields):
    """Yield a Langfuse observation, or None when tracing is off."""
    client = _client()
    if client is None:
        yield None
        return
    with client.start_as_current_observation(name=name, as_type=as_type, **fields) as observation:
        yield observation
