"""Lecture et validation du catalogue JSON, avec cache invalidé par métadonnées."""

import json
import logging
from pathlib import Path
from threading import RLock

from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)
STATUSES = frozenset({'existing', 'in_development', 'future_scenario'})
TOP_KEYS = {'museum', 'domains', 'rooms', 'achievements'}
MUSEUM_KEYS = {
    'name', 'perspective_year', 'start_year', 'end_year', 'description',
    'disclaimer', 'facts_checked_on',
}
ACHIEVEMENT_TEXT_KEYS = {
    'id', 'title', 'domain', 'room_id', 'problem', 'description', 'solution',
    'impact', 'real_world_inspiration', 'reality_status',
    'historical_perspective', 'image_prompt',
}


class DataUnavailable(APIException):
    status_code = 503
    default_detail = 'Les données du musée sont indisponibles.'
    default_code = 'data_unavailable'


_lock = RLock()
_cache_key = None
_cache_data = None


def _require_text(record, keys):
    if not isinstance(record, dict) or not keys <= record.keys():
        raise ValueError('Champs requis manquants')
    if any(not isinstance(record[key], str) for key in keys):
        raise ValueError('Type de champ texte invalide')


def validate_data(data):
    """Valide le document entier avant de l'exposer à l'API."""
    if not isinstance(data, dict) or not TOP_KEYS <= data.keys():
        raise ValueError('Sections principales invalides')
    museum = data['museum']
    _require_text(museum, MUSEUM_KEYS - {'perspective_year', 'start_year', 'end_year'})
    for key in ('perspective_year', 'start_year', 'end_year'):
        if type(museum.get(key)) is not int:
            raise ValueError('Année du musée invalide')
    if not museum['start_year'] <= museum['end_year'] <= museum['perspective_year']:
        raise ValueError('Période du musée invalide')
    for section in ('domains', 'rooms', 'achievements'):
        if not isinstance(data[section], list):
            raise ValueError('Liste du catalogue invalide')
    ids = {}
    for section, text_keys in (
        ('domains', {'id', 'name'}),
        ('rooms', {'id', 'name', 'description'}),
        ('achievements', ACHIEVEMENT_TEXT_KEYS),
    ):
        seen = set()
        for item in data[section]:
            _require_text(item, text_keys)
            if not item['id'] or item['id'] in seen:
                raise ValueError('Identifiant vide ou dupliqué')
            seen.add(item['id'])
        ids[section] = seen
    for room in data['rooms']:
        if type(room.get('order')) is not int or room['order'] < 0:
            raise ValueError('Ordre de salle invalide')
    for item in data['achievements']:
        if (type(item.get('year')) is not int or
                not museum['start_year'] <= item['year'] <= museum['end_year']):
            raise ValueError('Année de réalisation invalide')
        if item['domain'] not in ids['domains'] or item['room_id'] not in ids['rooms']:
            raise ValueError('Référence de réalisation invalide')
        if item['reality_status'] not in STATUSES:
            raise ValueError('Statut de réalité invalide')
        if (not isinstance(item.get('tags'), list) or
                not all(isinstance(t, str) for t in item['tags'])):
            raise ValueError('Tags invalides')
        if (not isinstance(item.get('sources'), list) or
                not all(isinstance(s, str) for s in item['sources'])):
            raise ValueError('Sources invalides')
    return data


def get_data():
    """Charge le JSON UTF-8 une fois par version de fichier."""
    global _cache_key, _cache_data
    path = Path(settings.MUSEUM_DATA_PATH).resolve()
    try:
        stat = path.stat()
        key = (path, stat.st_mtime_ns, stat.st_size)
        with _lock:
            if key != _cache_key:
                with path.open(encoding='utf-8') as source:
                    data = validate_data(json.load(source))
                _cache_data = data
                _cache_key = key
            return _cache_data
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError):
        logger.exception('Impossible de charger le catalogue du musée')
        raise DataUnavailable() from None
