# LCSH MARC mirror

A full, current copy of **Library of Congress Subject Headings** as MARC authority
records, rebuilt weekly from LC's own id.loc.gov service, plus the small script that
builds it so anyone can make their own.

**Download the latest release:** https://bibliotecaalonsocossio.com/lcshmirror/

The same code also mirrors **LC Genre/Form Terms (LCGFT)**:
https://bibliotecaalonsocossio.com/lcgftmirror/ (files `lcgft-YYYYMMDD.*`, see below). LCGFT changes
only a few times a year, so it is checked weekly but a new release is made only when LC changed something.

**Unofficial.** Not affiliated with or endorsed by the Library of Congress or the US Government.

## What you get

Each release (`lcsh-YYYYMMDD.*`):

| file | contents |
|---|---|
| `lcsh-YYYYMMDD.mrc` | every LCSH authority record, MARC 21 (UTF-8, leader/09 = `a`) |
| `lcsh-YYYYMMDD.mrcxml` | the same records as MARCXML |
| `manifest-YYYYMMDD.csv` | one row per record: LCCN, 005 (last changed at LC), heading; UTF-8 with a BOM so Excel opens it correctly (all CSVs, since 20261211) |
| `SHA256SUMS-YYYYMMDD` | checksums |

Record content is exactly as LC serves it, including 005/008/040: same fields,
order and values. The files are written by pymarc, so they are not byte-identical
to LC's MARCXML: the MARCXML is re-serialized, and the leader's computed
length/base-address positions are recalculated when writing `.mrc`.
Open them with MarcEdit (MarcBreaker) or any MARC tool.

Scope: every current heading in LC's LCSH bulk file (`subjects.madsrdf.jsonld.gz`),
plus the headings LC's change feed lists as newer. The bulk file can be weeks behind
id.loc.gov; the feed closes that gap.
Genre/Form Terms are a separate vocabulary with their own mirror (below); children's
headings are not included.

## Build it yourself

Anyone can run exactly the same process that builds this mirror; that's the point
of it being open. If you just need the data, though, downloading a release from the
mirror or the [Internet Archive](https://archive.org/search?query=identifier%3Alcsh-mirror-*)
is quicker for you and kinder to id.loc.gov: the 16-day harvest is already done, and
each download saves LC's service about 470,000 requests.

```
pip install -r requirements.txt
python harvest.py               # first run ~16 days, later runs minutes; resumable
python load.py data/release/lcsh-YYYYMMDD.mrc   # optional: searchable SQLite (a downloaded .mrc.gz works too)
python tui.py libel             # optional: terminal browser (Linux/macOS)
python publish.py [user@host:/path/]   # optional: gzip + latest.json, then rsync
```

For LC Genre/Form Terms set `MIRROR=lcgft` (see `vocab.py`). Everything then works
the same way from `genreForms.madsrdf.jsonld.gz` and `id.loc.gov/authorities/genreForms/`,
in its own working folder `data-lcgft/`, with files named `lcgft-YYYYMMDD.*` and
Internet Archive items `lcgft-mirror-YYYYMMDD`. About 2,700 terms, so the first run
takes a couple of hours.

```
MIRROR=lcgft python harvest.py                      # Linux / macOS
$env:MIRROR = "lcgft"; python harvest.py            # Windows PowerShell
set MIRROR=lcgft && python harvest.py               # Windows cmd
MIRROR=lcgft python publish.py [user@host:/path/]   # optional, as above
```

The same advice applies: if you only need the data, the
[releases on the Internet Archive](https://archive.org/search?query=identifier%3Alcgft-mirror-*)
save LC about 2,700 requests each. `load.py` and `tui.py` are LCSH only. Each run of
`harvest.py` writes a release; the public mirror goes one step further and keeps a new
release only when it differs from the last one (LCGFT changes a few times a year), but
that check lives in its weekly cron script, not here: compare `changes-*.csv` and
`deleted-*.csv` yourself if you want the same.

`harvest.py` reads LC's weekly bulk file to learn which headings exist and when each
last changed, adds anything newer from LC's change feed
(`id.loc.gov/authorities/subjects/feed/1`, a handful of requests), then downloads each new or changed heading as MARCXML from
`id.loc.gov/authorities/subjects/<id>.marcxml.xml`, one request every 3.1 seconds
(id.loc.gov's robots.txt asks for 3). The first run fetches everything; after that,
only what LC changed. A "slow down" answer stops the run; a server hiccup (an error,
a timeout, a page that isn't MARC) pauses 5 minutes and retries a few times, then stops.
Rerun and it resumes. Please keep the pace: it's a shared public service.

Some safety nets: if the change feed can't be read, the run goes on with the bulk file
and prints a warning; headings already taken from the feed stay until the bulk file
catches up. A heading LC answers 404 for is asked for again a week later. And a release
that would drop more than 500 headings at once is not written (LC removes a handful a
week, so that many means a bad bulk file); `touch data/allow-deletions` lets one through.

Progress is written to `data/dash/` (`status.json` + a small `index.html`) for a
dashboard. The build only runs when every heading is fetched.

## Say hello

If you use this mirror, I'd love to hear from you, even if it's just a line about which
library you're at or what you're using it for. Questions, bugs, a format you'd like, or a
record that doesn't import cleanly are all welcome too.

[Open an issue](https://github.com/iratedemon04/lcsh-mirror/issues) or write to me at
iratedemon04 at gmail dot com. I read everything, and I'm happy to answer in English or Spanish.

## Licence

Code: MIT (see `LICENSE`). Data: LC authority data is a US Government work, free of
copyright in the US; this compilation adds nothing and is dedicated to the public
domain (CC0). Source: Library of Congress, via https://id.loc.gov/.
