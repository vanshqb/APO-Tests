"""
Shared Store for APO single-process testing.

Since the user requested an InMemoryLightningStore, we need a way to spin up
the store in Python and let both the runner and the algorithm share it.
"""

import agentlightning as agl

# We keep a singleton reference to the store so both algo and runner can use it
_store = None

def get_shared_store():
    global _store
    if _store is None:
        _store = agl.InMemoryLightningStore()
    return _store
