"""Visites guidées générées à partir des salles, à 3 minutes par étape."""


def build_tours(data):
    tours = []
    for room in sorted(data['rooms'], key=lambda value: (value['order'], value['id'])):
        items = sorted(
            (item for item in data['achievements'] if item['room_id'] == room['id']),
            key=lambda item: (item['year'], item['id']),
        )
        steps = [{
            'step_order': index,
            'achievement_id': item['id'],
            'title': item['title'],
            'year': item['year'],
            'description': item['description'],
            'historical_perspective': item['historical_perspective'],
            'reality_status': item['reality_status'],
            'reality_label': {
                'existing': 'Fait réel',
                'in_development': 'Inspiré de recherches en cours',
                'future_scenario': 'Scénario imaginé',
            }[item['reality_status']],
        } for index, item in enumerate(items, 1)]
        tours.append({
            'id': room['id'], 'title': room['name'],
            'description': room['description'], 'room_id': room['id'],
            'total_steps': len(steps),
            'estimated_duration_minutes': 3 * len(steps),
            'steps': steps,
        })
    return tours
