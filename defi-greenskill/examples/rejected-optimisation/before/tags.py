def unique_tags(tags):
    """Remove duplicate tags, keeping the FIRST occurrence order (the UI displays them in that order)."""
    seen = []
    for t in tags:
        if t not in seen:
            seen.append(t)
    return seen
