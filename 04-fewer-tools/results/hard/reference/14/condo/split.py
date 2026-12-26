def allocate(total_cents, weights):
    if total_cents < 0 or not weights or any(type(w) is not int or w < 1 for w in weights.values()): raise ValueError("bad split")
    s = sum(weights.values())
    out = {n: total_cents * w // s for n, w in weights.items()}
    order = sorted(weights, key=lambda n: (-(total_cents * weights[n] % s), n))
    for n in order[: total_cents - sum(out.values())]: out[n] += 1
    return out
