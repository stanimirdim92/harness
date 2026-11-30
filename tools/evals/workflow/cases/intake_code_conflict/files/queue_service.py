"""Queues a profile search. The scheduled command calls enqueue()."""
MAX_SLOTS = 60
COOLDOWN_KEY = "provider:429:cooldown"


def enqueue(store, advertiser_id):
    # The provider answered 429 recently: wait, for every caller.
    if store.get(COOLDOWN_KEY):
        return "cooldown"
    if store.incr("slots") > MAX_SLOTS:
        store.decr("slots")
        return "busy"
    store.set(f"status:{advertiser_id}", "pending")
    store.rpush("queue:verify", advertiser_id)
    return "queued"
