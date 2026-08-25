# rss-digest-builder

`rss-digest-builder` collects RSS items into a small Markdown digest and remembers what it has already shown you. It is a Python stdlib project, so the only setup step is choosing a feed list.

## Quick start

Create `feeds.txt` with one RSS or Atom URL per line:

```text
# comments are ignored
https://dnsnotes.test/feed.xml
https://zonefile.test/rss
```

Run the digest for the last day:

```sh
python -m rssdigest feeds.txt --since 24h --db digest.sqlite3
```

A run prints Markdown like this:

```markdown
# RSS digest

## [DNS record types in one page](https://dnsnotes.test/records)
https://dnsnotes.test/feed.xml - 2024-06-11 09:15 UTC

A short tour of A, AAAA, CNAME, MX, and TXT records.

## [Reading zone files without surprises](https://zonefile.test/zone-files)
https://zonefile.test/rss - 2024-06-10 18:40 UTC

Parser edge cases around parentheses, TTLs, and escaped semicolons.
```

Write the digest to a file instead of stdout:

```sh
python -m rssdigest feeds.txt --since 7d --out digest.md
```

## How it works

The command reads each feed URL, parses RSS `<item>` and Atom `<entry>` elements, and keeps items inside the requested time window. Each item gets a stable id from its source, link, and title. The SQLite database stores that id, so the next run only prints new items.

If a feed cannot be fetched or parsed, the command prints a short warning and continues with the other feeds. The Markdown output is sorted newest first.

## Options

- `feeds_file`: path to a text file with one feed URL per line.
- `--since 24h`: age window; use `m`, `h`, or `d`, such as `90m`, `24h`, or `7d`.
- `--db digest.sqlite3`: SQLite file used for deduplication.
- `--out digest.md`: optional output path; stdout is used when omitted.
- `--limit 50`: maximum number of new items in one digest.

## Output format

The digest starts with `# RSS digest`. Every item becomes a level-two heading with a link, then a source line and the feed summary. Empty summaries are left out. When there are no new items, the file contains a single note instead of an empty list.

## Project layout

- `rssdigest/model.py`: the `FeedItem` dataclass and stable id helper.
- `rssdigest/store.py`: SQLite storage and insert-or-ignore deduplication.
- `rssdigest/cli.py`: argument parsing, feed fetching, XML parsing, and Markdown rendering.
- `tests/test_rssdigest.py`: unittest coverage for parsing, storage, rendering, and the command.

## Development and tests

The project targets Python 3.11 and uses only the standard library. Clone it from https://github.com/zk77cac/rss-digest-builder if you want a local checkout, then run:

```sh
python -m unittest discover -s tests
python -m py_compile rssdigest/*.py
```

The current limitations are simple: feed discovery is not supported, HTML is not converted to Markdown, and the database keeps item ids forever. Delete the SQLite file if you want a clean slate.
