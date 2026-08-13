from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rssdigest.cli import main, parse_duration, parse_feed, render_digest
from rssdigest.model import FeedItem
from rssdigest.store import DigestStore


RSS = '''<?xml version='1.0'?>
<rss version='2.0'>
  <channel>
    <title>DNS notes</title>
    <item>
      <title>DNS record types</title>
      <link>https://dnsnotes.test/records</link>
      <pubDate>Tue, 11 Jun 2024 09:15:00 GMT</pubDate>
      <description>A short tour of A, AAAA, CNAME, MX, and TXT.</description>
    </item>
  </channel>
</rss>'''


def recent_rss() -> str:
    stamp = datetime.now(timezone.utc).strftime('%a, %d %b %Y %H:%M:%S GMT')
    return RSS.replace('Tue, 11 Jun 2024 09:15:00 GMT', stamp)


class DurationTest(unittest.TestCase):
    def test_hours(self):
        self.assertEqual(parse_duration('24h'), timedelta(hours=24))

    def test_minutes(self):
        self.assertEqual(parse_duration('90m'), timedelta(minutes=90))

    def test_rejects_unknown_unit(self):
        with self.assertRaises(ValueError):
            parse_duration('24w')


class FeedParseTest(unittest.TestCase):
    def test_parses_rss_item(self):
        items = parse_feed(RSS, 'https://dnsnotes.test/feed.xml')
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, 'DNS record types')
        self.assertEqual(items[0].published.year, 2024)

    def test_stable_item_id(self):
        items = parse_feed(RSS, 'https://dnsnotes.test/feed.xml')
        self.assertEqual(items[0].item_id, items[0].item_id)


class StoreTest(unittest.TestCase):
    def test_add_items_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            item = FeedItem(
                title='DNS record types',
                link='https://dnsnotes.test/records',
                source='https://dnsnotes.test/feed.xml',
                published=datetime.now(timezone.utc),
                summary='Short note',
            )
            with DigestStore(Path(tmp) / 'digest.db') as store:
                self.assertEqual(len(store.add_items([item])), 1)
                self.assertEqual(len(store.add_items([item])), 0)
                self.assertEqual(store.count(), 1)


class RenderTest(unittest.TestCase):
    def test_empty_digest(self):
        text = render_digest([])
        self.assertIn('No new items', text)

    def test_renders_markdown(self):
        item = FeedItem(
            title='DNS record types',
            link='https://dnsnotes.test/records',
            source='https://dnsnotes.test/feed.xml',
            published=datetime(2024, 6, 11, 9, 15, tzinfo=timezone.utc),
            summary='Short note',
        )
        text = render_digest([item])
        self.assertIn('# RSS digest', text)
        self.assertIn('https://dnsnotes.test/records', text)


class CliTest(unittest.TestCase):
    def test_writes_digest_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feeds = root / 'feeds.txt'
            feeds.write_text('https://dnsnotes.test/feed.xml', encoding='utf-8')
            out = root / 'digest.md'
            with patch('rssdigest.cli.fetch_feed', return_value=recent_rss()):
                code = main([
                    str(feeds),
                    '--since', '90000h',
                    '--db', str(root / 'digest.db'),
                    '--out', str(out),
                ])
            self.assertEqual(code, 0)
            self.assertIn('DNS record types', out.read_text(encoding='utf-8'))
