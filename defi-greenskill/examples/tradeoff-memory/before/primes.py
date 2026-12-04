def count_primes_in_ranges(ranges):
    """For each (lo, hi) range, count primes in [lo, hi). Trial division, O(1) extra memory."""
    def is_prime(n):
        if n < 2:
            return False
        if n % 2 == 0:
            return n == 2
        f = 3
        while f * f <= n:
            if n % f == 0:
                return False
            f += 2
        return True
    return [sum(1 for n in range(lo, hi) if is_prime(n)) for lo, hi in ranges]
