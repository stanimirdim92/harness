"""VerifyProfile: runs one profile search. It expects enqueue() to have reserved a slot."""


def handle(store, advertiser_id, search):
    try:
        store.set(f"profiles:{advertiser_id}", search(advertiser_id))
        store.set(f"status:{advertiser_id}", "succeeded")
    finally:
        store.decr("slots")
