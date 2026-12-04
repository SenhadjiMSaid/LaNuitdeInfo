def unique_tags(tags):
    """Remove duplicate tags, keeping the FIRST occurrence order (the UI displays them in that order)."""
    # GreenSkill (gs-py-list-membership-in-loop): dict keys are unique AND keep insertion order,
    # so this is O(n) while preserving the first-occurrence order exactly.
    return list(dict.fromkeys(tags))
