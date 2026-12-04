def count_primes_in_ranges(ranges):
    """For each (lo, hi) range, count primes in [lo, hi). Sieve of Eratosthenes + prefix sums:
    far less CPU, but holds O(max_hi) memory - a resource TRADE-OFF that needs a human decision."""
    if not ranges:
        return []
    top = max(hi for _, hi in ranges)
    sieve = bytearray([1]) * max(top, 2)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, int(top ** 0.5) + 1):
        if sieve[p]:
            sieve[p * p::p] = bytes(len(range(p * p, top, p)))
    prefix = [0] * (top + 1)
    running = 0
    for i in range(top):
        running += sieve[i]
        prefix[i + 1] = running
    return [prefix[hi] - prefix[max(lo, 0)] if hi > lo else 0 for lo, hi in ranges]
