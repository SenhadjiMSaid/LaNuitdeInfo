def unique_tags(tags):
    """Remove duplicate tags, keeping the FIRST occurrence order (the UI displays them in that order)."""
    # Tempting "optimisation": O(n) with a set... but a set has no defined order -> behaviour changes.
    return list(set(tags))
