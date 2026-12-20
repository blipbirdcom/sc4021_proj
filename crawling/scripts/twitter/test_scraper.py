import os
import unittest
from collections import Counter
from importlib import reload
from unittest.mock import Mock, patch

import config
import scraper


class SearchTest(unittest.TestCase):
    def setUp(self):
        for override in (patch.dict(os.environ, {}, clear=True), patch("dotenv.load_dotenv"),
                         patch.object(scraper.time, "sleep"), patch.object(scraper, "save_progress"),
                         patch.object(scraper.requests, "get")):
            self.get = override.start()
            self.addCleanup(override.stop)

    def collect(self, **keys):
        os.environ.update(keys)
        reload(config)
        rows = []
        with patch.object(scraper, "BASE_URL", config.BASE_URL), patch.object(scraper, "HEADERS", config.HEADERS):
            scraper.search_tweets("ChatGPT", 5, rows, set(), set(), Counter(), Mock())
        return rows

    def test_repeated_cursor_keeps_valid_opinions(self):
        post = {"id": "7", "text": "I think ChatGPT is useful for explaining unfamiliar code to new students",
                "author": {"userName": "student"}}
        page = {"tweets": [post], "next_cursor": "again", "has_next_page": True}
        self.get.return_value = Mock(status_code=200, json=Mock(return_value=page))
        rows = self.collect(OPINIONS_BLIPBIRD_KEY=" new ", TWITTER_API_KEY="old")
        self.assertEqual([row["author"] for row in rows], ["student"])
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(self.get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertEqual(self.get.call_args.kwargs["headers"]["X-API-Key"], "new")
        self.assertEqual(self.get.call_args.kwargs["params"]["cursor"], "again")

    def test_legacy_redirect_does_not_forward_credentials(self):
        self.get.return_value.status_code = 302
        self.get.return_value.json.return_value = {}
        self.assertEqual(self.collect(TWITTER_API_KEY="old"), [])
        self.assertTrue(self.get.call_args.args[0].startswith("https://api.twitterapi.io/"))
        self.assertFalse(self.get.call_args.kwargs["allow_redirects"])
        self.get.return_value.json.assert_not_called()

    def test_no_credentials(self):
        self.get.return_value.json.return_value = {}
        self.assertEqual(self.collect(), [])
        self.get.assert_not_called()
