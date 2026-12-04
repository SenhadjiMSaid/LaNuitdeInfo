"""Recherche et filtres sur les réalisations en mémoire."""

import unicodedata

from rest_framework.exceptions import ValidationError

from .data_service import STATUSES

ORDER_FIELDS = {'year', 'title', 'id', 'domain', 'room_id', 'reality_status'}
SEARCH_FIELDS = (
    'title', 'tags', 'description', 'problem', 'solution', 'impact',
    'real_world_inspiration',
)


def normalize(value):
    return ''.join(
        char for char in unicodedata.normalize('NFKD', value.casefold())
        if not unicodedata.combining(char)
    )


def search_rank(item, query):
    needle = normalize(query)
    if needle in normalize(item['title']):
        return 0
    if any(needle in normalize(tag) for tag in item['tags']):
        return 1
    if needle in normalize(item['description']):
        return 2
    if any(needle in normalize(str(item[field])) for field in SEARCH_FIELDS[3:]):
        return 3
    return None


def _year(params, name, start, end):
    value = params.get(name)
    if value is None:
        return None
    try:
        year = int(value)
    except (TypeError, ValueError):
        raise ValidationError({name: 'Année invalide.'}) from None
    if not start <= year <= end:
        raise ValidationError({name: 'Année hors de la période du musée.'})
    return year


def filter_achievements(data, params, *, room_id=None, domain_id=None,
                        allow_ordering=True, allow_pagination=False, allowed_extra=()):
    """Retourne une nouvelle liste; les objets du catalogue ne sont jamais modifiés."""
    museum = data['museum']
    allowed = {
        'year', 'year_from', 'year_to', 'domain', 'room_id',
        'reality_status', 'tag', 'search', *allowed_extra,
    }
    if allow_ordering:
        allowed.add('ordering')
    if allow_pagination:
        allowed.update(('page', 'page_size'))
    unknown = set(params) - allowed
    if unknown:
        names = ', '.join(sorted(unknown))
        raise ValidationError({'parameters': f'Paramètres inconnus : {names}.'})
    start, end = museum['start_year'], museum['end_year']
    year = _year(params, 'year', start, end)
    year_from = _year(params, 'year_from', start, end)
    year_to = _year(params, 'year_to', start, end)
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ValidationError({'year_from': 'Doit être inférieur ou égal à year_to.'})
    if year is not None and (
        (year_from is not None and year < year_from) or
        (year_to is not None and year > year_to)
    ):
        raise ValidationError({'year': 'Incompatible avec la plage demandée.'})
    domain = params.get('domain', domain_id)
    room = params.get('room_id', room_id)
    if domain == '' or room == '':
        raise ValidationError({'filter': 'Identifiant vide.'})
    if domain and domain not in {d['id'] for d in data['domains']}:
        raise ValidationError({'domain': 'Domaine inconnu.'})
    if room and room not in {r['id'] for r in data['rooms']}:
        raise ValidationError({'room_id': 'Salle inconnue.'})
    if ((domain_id and domain and domain != domain_id) or
            (room_id and room and room != room_id)):
        raise ValidationError({'filter': 'Incompatible avec la ressource demandée.'})
    status = params.get('reality_status')
    if status is not None and status not in STATUSES:
        raise ValidationError({'reality_status': 'Statut inconnu.'})
    ordering = params.get('ordering', 'year')
    field = ordering.lstrip('-')
    if allow_ordering and field not in ORDER_FIELDS:
        raise ValidationError({'ordering': 'Champ de tri inconnu.'})
    tag = params.get('tag')
    if tag is not None and not tag.strip():
        raise ValidationError({'tag': 'Étiquette vide.'})
    query = params.get('search')
    if query is not None and not query.strip():
        raise ValidationError({'search': 'Recherche vide.'})
    result = [item for item in data['achievements'] if
              (year is None or item['year'] == year) and
              (year_from is None or item['year'] >= year_from) and
              (year_to is None or item['year'] <= year_to) and
              (not domain or item['domain'] == domain) and
              (not room or item['room_id'] == room) and
              (not status or item['reality_status'] == status) and
              (not tag or any(normalize(tag) == normalize(t) for t in item['tags'])) and
              (not query or search_rank(item, query) is not None)]
    result.sort(
        key=lambda item: (
            item[field] if allow_ordering else item['year'], item['id'],
        ),
        reverse=allow_ordering and ordering.startswith('-'),
    )
    if query and 'ordering' not in params:
        result.sort(key=lambda item: search_rank(item, query))
    return result
