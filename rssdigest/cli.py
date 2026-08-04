from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

from .model import FeedItem
from .store import DigestStore


DURATION_RE = re.compile(r'^(\d+)([mhd])$')


def parse_duration(value: str) -> timedelta:
    match = DURATION_RE.fullmatch(value.strip().lower())
    if not match:
        raise ValueError('use a duration like 90m, 24h, or 7d')
    amount = int(match.group(1))
    unit = match.group(2)
    if amount <= 0:
        raise ValueError('duration must be positive')
    return {'m': timedelta(minutes=amount), 'h': timedelta(hours=amount), 'd': timedelta(days=amount)}[unit]


def parse_date(value: str) -> datetime:
    text = value.strip()
    if not text:
        return datetime.now(timezone.utc)
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        parsed = None
    if parsed is not None:
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    cleaned = text.replace('Z', '+00:00')
    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError:
        return datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _tag_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1].lower()


def _child_text(node: ET.Element, names: set[str]) -> str:
    for child in node:
        if _tag_name(child.tag) in names:
            return (child.text or '').strip()
    return ''


def _link_value(node: ET.Element) -> str:
    for child in node:
        if _tag_name(child.tag) != 'link':
            continue
        href = child.attrib.get('href', '').strip()
        if href:
            return href
        text = (child.text or '').strip()
        if text:
            return text
    return ''


def parse_feed(xml_text: str, source: str) -> list[FeedItem]:
    root = ET.fromstring(xml_text)
    items: list[FeedItem] = []
    for node in root.iter():
        if _tag_name(node.tag) not in {'item', 'entry'}:
            continue
        title = _child_text(node, {'title'})
        link = _link_value(node)
        if not title or not link:
            continue
        published = parse_date(_child_text(node, {'pubdate', 'published', 'updated', 'date'}))
        summary = _child_text(node, {'description', 'summary', 'content'})
        items.append(FeedItem(title=title, link=link, source=source, published=published, summary=summary))
    return items


def render_digest(items: list[FeedItem]) -> str:
    lines = ['# RSS digest', '']
    if not items:
        lines.append('No new items in the selected window.')
        return '\n'.join(lines).rstrip() + '\n'
    for item in items:
        stamp = item.published.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        lines.append(f'## [{item.title}]({item.link})')
        lines.append(f'{item.source} - {stamp}')
        lines.append('')
        if item.summary:
            lines.append(item.summary)
            lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def read_feeds(path: Path) -> list[str]:
    feeds = []
    for line in path.read_text(encoding='utf-8').splitlines():
        value = line.strip()
        if value and not value.startswith('#'):
            feeds.append(value)
    return feeds


def fetch_feed(url: str, timeout: float = 10.0) -> str:
    request = urllib.request.Request(url, headers={'User-Agent': 'rssdigest/0.1'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode('utf-8', errors='replace')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog='rssdigest')
    parser.add_argument('feeds_file', type=Path)
    parser.add_argument('--since', default='24h')
    parser.add_argument('--db', default='rssdigest.sqlite3', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--limit', type=int, default=50)
    args = parser.parse_args(argv)
    try:
        window = parse_duration(args.since)
    except ValueError as exc:
        parser.error(str(exc))
    if args.limit <= 0:
        parser.error('--limit must be positive')
    cutoff = datetime.now(timezone.utc) - window
    feeds = read_feeds(args.feeds_file)
    if not feeds:
        parser.error('feeds file has no URLs')
    with DigestStore(args.db) as store:
        collected: list[FeedItem] = []
        for url in feeds:
            try:
                body = fetch_feed(url)
            except Exception as exc:
                print(f'skip {url}: {exc}', file=sys.stderr)
                continue
            try:
                items = parse_feed(body, url)
            except ET.ParseError as exc:
                print(f'skip {url}: bad xml ({exc})', file=sys.stderr)
                continue
            collected.extend(item for item in items if item.published >= cutoff)
        fresh = store.add_items(collected)
        fresh.sort(key=lambda item: item.published, reverse=True)
        digest = render_digest(fresh[:args.limit])
    if args.out:
        args.out.write_text(digest, encoding='utf-8')
    else:
        sys.stdout.write(digest)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
