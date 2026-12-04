"""Points d'entrée REST publics, exclusivement en lecture."""

import logging
import random
import json
from collections import defaultdict

from django.conf import settings
from django.http import HttpResponse
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView, exception_handler

from .serializers import (
    AchievementSerializer, DomainSerializer, MuseumSerializer, RoomSerializer,
    TourSerializer,
)
from .services.data_service import DataUnavailable, get_data
from .services.search_service import filter_achievements, search_rank
from .services.statistics_service import get_statistics
from .services.tour_service import build_tours

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception('Erreur API inattendue', exc_info=exc)
        return Response(
            {'error': {'code': 'internal_error', 'message': 'Erreur interne.'}},
            status=500,
        )
    details = response.data
    code = exc.get_codes() if hasattr(exc, 'get_codes') else 'error'
    if isinstance(code, (dict, list)) or response.status_code == 400:
        code = 'invalid_parameters'
    response.data = {'error': {
        'code': str(code),
        'message': (
            'Paramètres invalides.' if response.status_code == 400
            else str(exc.detail)
        ),
        **({'details': details} if response.status_code == 400 else {}),
    }}
    return response


def get_item(items, item_id):
    item = next((value for value in items if value['id'] == item_id), None)
    if item is None:
        raise NotFound('Ressource inexistante.')
    return item


def counted_items(data, section, field):
    counts = defaultdict(int)
    for item in data['achievements']:
        counts[item[field]] += 1
    return [
        {**item, 'achievements_count': counts[item['id']]}
        for item in data[section]
    ]


def paginate(request, items):
    def positive(name, default):
        raw = request.query_params.get(name, str(default))
        try:
            value = int(raw)
        except ValueError:
            raise ValidationError({name: 'Entier positif attendu.'}) from None
        if value < 1:
            raise ValidationError({name: 'Entier positif attendu.'})
        return value

    page = positive('page', 1)
    size = positive('page_size', 20)
    if size > 100:
        raise ValidationError({'page_size': 'Maximum 100.'})
    count = len(items)
    if page > max(1, (count + size - 1) // size):
        raise ValidationError({'page': 'Page inexistante.'})

    def url(number):
        query = request.query_params.copy()
        query['page'] = number
        return request.build_absolute_uri(f'{request.path}?{query.urlencode()}')

    return {
        'count': count,
        'next': url(page + 1) if page * size < count else None,
        'previous': url(page - 1) if page > 1 else None,
        'results': AchievementSerializer(
            items[(page - 1) * size:page * size], many=True,
        ).data,
    }


class ReadOnlyView(APIView):
    http_method_names = ['get', 'head', 'options']


class IndexView(ReadOnlyView):
    def get(self, request):
        return Response({'routes': {
            'health': '/api/health/', 'museum': '/api/museum/',
            'domains': '/api/domains/', 'rooms': '/api/rooms/',
            'achievements': '/api/achievements/', 'timeline': '/api/timeline/',
            'search': '/api/search/?q=robot', 'stats': '/api/stats/',
            'tours': '/api/tours/', 'schema': '/api/schema/',
            'docs': '/api/docs/',
        }})


class HealthView(ReadOnlyView):
    def get(self, request):
        try:
            get_data()
        except DataUnavailable:
            return Response(
                {'status': 'unavailable', 'data_available': False}, status=503,
            )
        return Response({'status': 'ok', 'data_available': True})


class MuseumView(ReadOnlyView):
    def get(self, request):
        return Response(MuseumSerializer(get_data()['museum']).data)


class DomainListView(ReadOnlyView):
    def get(self, request):
        items = counted_items(get_data(), 'domains', 'domain')
        return Response(DomainSerializer(items, many=True).data)


class DomainDetailView(ReadOnlyView):
    def get(self, request, domain_id):
        data = get_data()
        items = counted_items(data, 'domains', 'domain')
        return Response(DomainSerializer(get_item(items, domain_id)).data)


class RoomListView(ReadOnlyView):
    def get(self, request):
        rooms = counted_items(get_data(), 'rooms', 'room_id')
        rooms.sort(key=lambda item: (item['order'], item['id']))
        return Response(RoomSerializer(rooms, many=True).data)


class RoomDetailView(ReadOnlyView):
    def get(self, request, room_id):
        rooms = counted_items(get_data(), 'rooms', 'room_id')
        return Response(RoomSerializer(get_item(rooms, room_id)).data)


class AchievementListView(ReadOnlyView):
    def get(self, request, room_id=None, domain_id=None):
        data = get_data()
        if room_id:
            get_item(data['rooms'], room_id)
        if domain_id:
            get_item(data['domains'], domain_id)
        items = filter_achievements(
            data, request.query_params, room_id=room_id,
            domain_id=domain_id, allow_pagination=True,
        )
        return Response(paginate(request, items))


class AchievementDetailView(ReadOnlyView):
    def get(self, request, achievement_id):
        item = get_item(get_data()['achievements'], achievement_id)
        return Response(AchievementSerializer(item).data)


class RandomView(ReadOnlyView):
    def get(self, request):
        items = filter_achievements(get_data(), request.query_params)
        if not items:
            raise NotFound('Aucune réalisation pour ces filtres.')
        return Response(AchievementSerializer(random.choice(items)).data)


class FeaturedView(ReadOnlyView):
    def get(self, request):
        data = get_data()
        items = filter_achievements(data, request.query_params)
        if not items:
            return Response([])
        by_room = defaultdict(list)
        for item in items:
            by_room[item['room_id']].append(item)
        chosen = []
        rooms = sorted(data['rooms'], key=lambda value: (value['order'], value['id']))
        for index, room in enumerate(rooms):
            candidates = by_room.get(room['id'], [])
            if candidates:
                # Choix déterministe étalé de la première à la dernière période.
                position = (index * (len(candidates) - 1)) // max(1, len(rooms) - 1)
                chosen.append(candidates[position])
        return Response(AchievementSerializer(chosen, many=True).data)


class TimelineView(ReadOnlyView):
    def get(self, request):
        items = filter_achievements(
            get_data(), request.query_params, allow_ordering=False,
        )
        groups = defaultdict(list)
        for item in items:
            groups[item['year']].append(item)
        return Response([{
            'year': year, 'count': len(groups[year]),
            'achievements': AchievementSerializer(groups[year], many=True).data,
        } for year in sorted(groups)])


class SearchView(ReadOnlyView):
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            raise ValidationError({'q': 'Recherche non vide requise.'})
        items = filter_achievements(
            get_data(), request.query_params, allow_pagination=True,
            allowed_extra=('q',),
        )
        items = [item for item in items if search_rank(item, query) is not None]
        if 'ordering' not in request.query_params:
            items.sort(
                key=lambda item: (search_rank(item, query), item['year'], item['id'])
            )
        return Response(paginate(request, items))


class StatsView(ReadOnlyView):
    def get(self, request):
        return Response(get_statistics(get_data()))


class TourListView(ReadOnlyView):
    def get(self, request):
        return Response(TourSerializer(build_tours(get_data()), many=True).data)


class TourDetailView(ReadOnlyView):
    def get(self, request, room_id):
        tour = get_item(build_tours(get_data()), room_id)
        return Response(TourSerializer(tour).data)


class SchemaView(ReadOnlyView):
    def get(self, request):
        path = settings.BASE_DIR / 'docs' / 'openapi.json'
        with path.open(encoding='utf-8') as source:
            return Response(json.load(source))


class DocsView(ReadOnlyView):
    def get(self, request):
        html = '''<!doctype html><html lang="fr"><meta charset="utf-8">
<title>Museum of Humanity — API</title>
<link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
<body><div id="swagger-ui"></div><noscript>Activer JavaScript pour Swagger UI.</noscript>
<p>Schéma téléchargeable : <a href="/api/schema/">/api/schema/</a>.</p>
<script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>if (window.SwaggerUIBundle) SwaggerUIBundle({url:'/api/schema/',dom_id:'#swagger-ui'});</script>
</body></html>'''
        return HttpResponse(html, content_type='text/html; charset=utf-8')
