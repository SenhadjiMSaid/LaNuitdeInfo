"""Agrégations calculées sur le catalogue courant."""

from collections import Counter


def get_statistics(data):
    items = data['achievements']
    years = [item['year'] for item in items]

    def counts(field):
        return dict(sorted(Counter(item[field] for item in items).items()))

    return {
        'total_achievements': len(items),
        'total_rooms': len(data['rooms']),
        'total_domains': len(data['domains']),
        'achievements_by_year': counts('year'),
        'achievements_by_domain': counts('domain'),
        'achievements_by_room': counts('room_id'),
        'achievements_by_reality_status': counts('reality_status'),
        'earliest_year': min(years, default=None),
        'latest_year': max(years, default=None),
    }
