from psycopg2 import DatabaseError

from listenbrainz.db.testing import DatabaseTestCase
from listenbrainz.webserver.testing import ServerTestCase

from unittest import mock
from flask import Response
from werkzeug.exceptions import InternalServerError
from listenbrainz.webserver import _add_retry_after_header


class APIErrorTestCase(DatabaseTestCase, ServerTestCase):

    def setUp(self):
        ServerTestCase.setUp(self)
        DatabaseTestCase.setUp(self)
        self.app.config["TESTING"] = False

    @mock.patch('listenbrainz.webserver.views.stats_api.db_user.get_by_mb_id')
    def test_api_error_unexpected_error_returns_json(self, mock_db_get):
        mock_db_get.side_effect = DatabaseError()
        r = self.client.get('/1/stats/user/iliekcomputers/artists')
        self.assert500(r)
        self.assertEqual(r.json['error'], 'An unknown error occured.')

    def test_add_retry_after_header(self):
        response = Response(status=429)
        response.headers["X-RateLimit-Reset-In"] = "12"
        _add_retry_after_header(response)
        self.assertEqual(response.headers["Retry-After"], "12")

    def test_add_retry_after_rounds_fractional_wait_up(self):
        response = Response(status=429)
        response.headers["X-RateLimit-Reset-In"] = "2.25"
        _add_retry_after_header(response)
        self.assertEqual(response.headers["Retry-After"], "3")

    def test_add_retry_after_preserves_existing_header(self):
        response = Response(status=429)
        response.headers["X-RateLimit-Reset-In"] = "12"
        response.headers["Retry-After"] = "20"
        _add_retry_after_header(response)
        self.assertEqual(response.headers["Retry-After"], "20")

    def test_add_retry_after_ignores_non_429_response(self):
        response = Response(status=200)
        response.headers["X-RateLimit-Reset-In"] = "12"
        _add_retry_after_header(response)
        self.assertNotIn("Retry-After", response.headers)
