"""Tests fonctionnels de l'API et de l'intégrité du catalogue."""

import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import override_settings
from rest_framework.test import APITestCase

from .services.data_service import get_data, validate_data


class CatalogTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.data = get_data()
        cls.first = cls.data['achievements'][0]
        cls.room = cls.data['rooms'][0]
        cls.domain = cls.data['domains'][0]

    def test_json_structure_and_references(self):
        data = validate_data(deepcopy(self.data))
        self.assertIn('disclaimer', data['museum'])
        for section in ('domains', 'rooms', 'achievements'):
            ids = [item['id'] for item in data[section]]
            self.assertEqual(len(ids), len(set(ids)))
        domains = {item['id'] for item in data['domains']}
        rooms = {item['id'] for item in data['rooms']}
        for item in data['achievements']:
            self.assertIn(item['domain'], domains)
            self.assertIn(item['room_id'], rooms)

    def test_invalid_structure(self):
        for mutation in ('duplicate', 'reference', 'year', 'status'):
            data = deepcopy(self.data)
            item = data['achievements'][0]
            if mutation == 'duplicate':
                data['achievements'][1]['id'] = item['id']
            elif mutation == 'reference':
                item['room_id'] = 'missing'
            elif mutation == 'year':
                item['year'] = '2030'
            else:
                item['reality_status'] = 'unknown'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_data(data)

    def test_museum_and_health(self):
        self.assertEqual(self.client.get('/api/health/').status_code, 200)
        response = self.client.get('/api/museum/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['disclaimer'], self.data['museum']['disclaimer'],
        )

    def test_rooms_domains_and_details(self):
        rooms = self.client.get('/api/rooms/').data
        self.assertEqual(
            [room['order'] for room in rooms],
            sorted(room['order'] for room in rooms),
        )
        room_response = self.client.get(f"/api/rooms/{self.room['id']}/")
        self.assertEqual(room_response.data['id'], self.room['id'])
        self.assertEqual(self.client.get('/api/domains/').status_code, 200)
        domain_response = self.client.get(f"/api/domains/{self.domain['id']}/")
        self.assertEqual(domain_response.data['id'], self.domain['id'])
        self.assertEqual(
            sum(room['achievements_count'] for room in rooms),
            len(self.data['achievements']),
        )
        for path in (
            f"/api/rooms/{self.room['id']}/achievements/",
            f"/api/domains/{self.domain['id']}/achievements/",
        ):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_achievement_detail_and_unknown_ids(self):
        response = self.client.get(f"/api/achievements/{self.first['id']}/")
        self.assertEqual(response.data['reality_status'], self.first['reality_status'])
        self.assertIn('reality_label', response.data)
        self.assertIsNone(response.data['image_url'])
        self.assertEqual(response.data['sources'], self.first['sources'])
        for url in ('/api/achievements/no-such-id/', '/api/rooms/no-such-id/',
                    '/api/domains/no-such-id/', '/api/tours/no-such-id/'):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_filters_and_combinations(self):
        item = self.first
        params = {'year': item['year'], 'domain': item['domain'],
                  'room_id': item['room_id'], 'reality_status': item['reality_status']}
        response = self.client.get('/api/achievements/', params)
        self.assertEqual(response.status_code, 200)
        self.assertIn(item['id'], [value['id'] for value in response.data['results']])
        for key in params:
            response = self.client.get('/api/achievements/', {key: params[key]})
            self.assertEqual(response.status_code, 200)
        period = {'year_from': item['year'], 'year_to': item['year']}
        response = self.client.get('/api/achievements/', period)
        self.assertEqual(response.status_code, 200)

    def test_invalid_parameters(self):
        cases = [
            {'year': 'abc'}, {'year': 9999}, {'year_from': 2040, 'year_to': 2030},
            {'domain': 'missing'}, {'room_id': 'missing'},
            {'reality_status': 'fiction'},
            {'ordering': 'bogus'}, {'page': 0}, {'page_size': 101},
            {'tag': ''}, {'domain': ''}, {'unknown': 'value'},
        ]
        for params in cases:
            with self.subTest(params=params):
                response = self.client.get('/api/achievements/', params)
                self.assertEqual(response.status_code, 400)
                self.assertIn('error', response.data)
        self.assertEqual(self.client.get('/api/search/').status_code, 400)
        empty = self.client.get('/api/achievements/', {'tag': 'no-such-tag'})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.data['results'], [])

    def test_search_accent_and_case(self):
        response = self.client.get('/api/search/', {'q': 'ENERGIE'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['count'] > 0)
        self.assertTrue(
            all('reality_status' in item for item in response.data['results'])
        )
        response = self.client.get('/api/achievements/', {'search': 'ENERGIE'})
        self.assertEqual(response.status_code, 200)

    def test_pagination_and_ordering(self):
        response = self.client.get('/api/achievements/', {'page_size': 2})
        self.assertEqual(len(response.data['results']), 2)
        self.assertEqual(response.data['count'], len(self.data['achievements']))
        self.assertIsNotNone(response.data['next'])
        ordered = self.client.get(
            '/api/achievements/', {'ordering': '-year', 'page_size': 100},
        ).data['results']
        self.assertEqual(
            [item['year'] for item in ordered],
            sorted((item['year'] for item in ordered), reverse=True),
        )

    def test_timeline_stats_random_featured_tours(self):
        timeline = self.client.get('/api/timeline/').data
        self.assertEqual(
            sum(group['count'] for group in timeline),
            len(self.data['achievements']),
        )
        self.assertEqual(
            [group['year'] for group in timeline],
            sorted(group['year'] for group in timeline),
        )
        self.assertIn('reality_status', timeline[0]['achievements'][0])
        filtered = self.client.get('/api/timeline/', {'room_id': self.room['id']}).data
        self.assertTrue(all(
            item['room_id'] == self.room['id']
            for group in filtered for item in group['achievements']
        ))
        stats = self.client.get('/api/stats/').data
        self.assertEqual(stats['total_achievements'], len(self.data['achievements']))
        self.assertEqual(stats['total_rooms'], len(self.data['rooms']))
        self.assertEqual(stats['total_domains'], len(self.data['domains']))
        random_item = self.client.get(
            '/api/achievements/random/', {'domain': self.first['domain']},
        ).data
        self.assertEqual(random_item['domain'], self.first['domain'])
        featured = self.client.get('/api/achievements/featured/').data
        self.assertEqual(featured, self.client.get('/api/achievements/featured/').data)
        self.assertGreater(len({item['room_id'] for item in featured}), 1)
        self.assertGreater(len({item['year'] // 10 for item in featured}), 1)
        tours = self.client.get('/api/tours/').data
        self.assertEqual(len(tours), len(self.data['rooms']))
        for tour in tours:
            self.assertEqual(
                tour['estimated_duration_minutes'], 3 * tour['total_steps'],
            )
            self.assertEqual(
                [step['year'] for step in tour['steps']],
                sorted(step['year'] for step in tour['steps']),
            )
            self.assertTrue(all('reality_status' in step for step in tour['steps']))
        tour_response = self.client.get(f"/api/tours/{self.room['id']}/")
        self.assertEqual(tour_response.status_code, 200)

    def test_read_only_and_cors(self):
        for method in ('post', 'put', 'patch', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)('/api/achievements/', {})
                self.assertEqual(response.status_code, 405)
        response = self.client.options(
            '/api/achievements/', HTTP_ORIGIN='http://localhost:5173',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )
        self.assertEqual(
            response['Access-Control-Allow-Origin'], 'http://localhost:5173',
        )

    def test_missing_and_invalid_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'catalog.json'
            with override_settings(MUSEUM_DATA_PATH=path):
                with self.assertLogs('museum.services.data_service', level='ERROR'):
                    self.assertEqual(self.client.get('/api/health/').status_code, 503)
                    response = self.client.get('/api/museum/')
                    self.assertEqual(response.status_code, 503)
                    self.assertNotIn(str(path), str(response.data))
                    path.write_text('{invalid', encoding='utf-8')
                    self.assertEqual(self.client.get('/api/health/').status_code, 503)

    def test_cache_invalidation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'catalog.json'
            data = deepcopy(self.data)
            path.write_text(json.dumps(data), encoding='utf-8')
            with override_settings(MUSEUM_DATA_PATH=path):
                self.assertEqual(get_data()['museum']['name'], data['museum']['name'])
                data['museum']['name'] = 'Updated Museum'
                path.write_text(json.dumps(data), encoding='utf-8')
                self.assertEqual(get_data()['museum']['name'], 'Updated Museum')

    def test_schema_routes_match(self):
        schema = self.client.get('/api/schema/').data
        self.assertEqual(schema['openapi'], '3.0.3')
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)
        postman_path = (
            Path(__file__).resolve().parent.parent / 'docs' /
            'Museum_of_Humanity.postman_collection.json'
        )
        postman = json.loads(postman_path.read_text(encoding='utf-8'))
        self.assertEqual(len(schema['paths']), len(postman['item']))
        for item in postman['item']:
            path = item['request']['url'].removeprefix('{{base_url}}')
            with self.subTest(path=path):
                self.assertEqual(item['request']['method'], 'GET')
                self.assertEqual(self.client.get(path).status_code, 200)
