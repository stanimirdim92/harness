import random
from collections import Counter

probs = {"cat": 0.60, "dog": 0.30, "fish": 0.10}


def next_token(probs, temperature=1.0, top_k=None):
    # 1. sort the candidates by probability
    candidates = sorted(probs.items(), key=lambda x: x[1], reverse=True)
    # 2. top-k: keep only the first k candidates
    candidates = candidates[:top_k]
    # 3. temperature changes their chances
    words = [w for w, p in candidates]
    weights = [p ** (1 / temperature) for w, p in candidates]
    # 4. draw ONE token
    return random.choices(words, weights)[0]


print("one draw:  ", next_token(probs, temperature=2, top_k=2))
print("no top-k:  ", Counter(next_token(probs, 2) for _ in range(10_000)))
print("top-k = 2: ", Counter(next_token(probs, 2, 2) for _ in range(10_000)))
