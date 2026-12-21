# LCSH and LCGFT MARC mirrors

Full, current copies of two Library of Congress vocabularies as MARC authority records,
taken from LC's own id.loc.gov service, plus the small script that builds them so anyone
can make their own.

| vocabulary | download the latest release | new releases |
|---|---|---|
| Library of Congress Subject Headings (LCSH) | https://bibliotecaalonsocossio.com/lcshmirror/ | every week |
| LC Genre/Form Terms (LCGFT) | https://bibliotecaalonsocossio.com/lcgftmirror/ | checked every week, released when LC changed something (a few times a year) |

Every release is also kept on the Internet Archive:
[LCSH](https://archive.org/search?query=identifier%3Alcsh-mirror-*),
[LCGFT](https://archive.org/search?query=identifier%3Alcgft-mirror-*).

**One codebase for both.** This repository builds both mirrors with the same code; one
setting picks the vocabulary. With nothing set it builds LCSH; with `MIRROR=lcgft` it
builds the genre/form terms ([how](#mirroring-lcgft)). It is called `lcsh-mirror`
because LCSH came first.

**Unofficial.** Not affiliated with or endorsed by the Library of Congress or the US Government.

## What you get

Each release is a set of files named after the vocabulary and the date it was built
(`lcsh-20261218.mrc`, `lcgft-20261220.mrc`, and so on):

| file | contents |
|---|---|
| `lcsh-YYYYMMDD.mrc` | every authority record, MARC 21 (UTF-8, leader/09 = `a`) |
| `lcsh-YYYYMMDD.mrcxml` | the same records as MARCXML |
| `manifest-YYYYMMDD.csv` | one row per record: LCCN, 005 (when LC last changed it), heading |
| `changes-YYYYMMDD.mrc` / `.mrcxml` / `.csv` | only the records that are new or changed since the release before (not in the very first release) |
| `deleted-YYYYMMDD.csv` | the records LC removed since the release before: LCCN, heading (not in the very first release) |
| `SHA256SUMS-YYYYMMDD` | checksums of all of the above |

For LCGFT, read `lcgft-` wherever this says `lcsh-`. The CSV files are UTF-8 with a
byte-order mark, so Excel opens them with the accents intact.

Record content is exactly as LC serves it, including 005/008/040: same fields,
order and values. The files are written by pymarc, so they are not byte-identical
to LC's MARCXML: the MARCXML is re-serialized, and the leader's computed
length/base-address positions are recalculated when writing `.mrc`.
Open them with MarcEdit (MarcBreaker) or any MARC tool.

Scope: every current heading LC publishes. LC lists them in a bulk file it regenerates
about once a week (`subjects.madsrdf.jsonld.gz` for LCSH), and that file can be weeks
behind the live id.loc.gov site, so the headings LC's feed of recent changes lists as
newer are added too. Children's headings and name authorities are not included.

## Build it yourself

Anyone can run exactly the same process that builds these mirrors; that's the point
of them being open. If you only need the data, though, downloading a release (links
above) is quicker for you and kinder to id.loc.gov: building LCSH from scratch takes
about 16 days of polite requests (one every 3 seconds, about 470,000 of them), and a
download needs none.

You need Python 3 (tested with 3.12 and 3.14). Then:

```
pip install -r requirements.txt
python harvest.py               # downloads every heading and writes a release; first run ~16 days, later runs minutes
```

The run can be stopped at any time (Ctrl-C, a reboot) and picks up where it left off
when you run it again. Everything goes into a working folder, `data/`: the release
files in `data/release/`, and a small database of what has been downloaded so far.

Optional extras, LCSH only:

```
python load.py data/release/lcsh-YYYYMMDD.mrc   # builds a searchable database (data/lcsh.db); a downloaded .mrc.gz works too
python tui.py libel                              # search it from the terminal ("libel" is just an example search; Linux/macOS)
```

Only needed if you run a public mirror of your own:

```
python publish.py [user@host:/path/]   # gzip the newest release, write latest.json and the download-page snippets, optionally rsync them to a server
python archive.py                      # copy each release to the Internet Archive (needs an archive.org account and `ia configure`)
```

### How the harvest works

`harvest.py` reads LC's bulk file to learn which headings exist and when each
last changed, adds anything newer from LC's change feed
(`id.loc.gov/authorities/subjects/feed/1`, a handful of requests), then downloads each new or changed heading as MARCXML from
`id.loc.gov/authorities/subjects/<id>.marcxml.xml`, one request every 3.1 seconds
(id.loc.gov's robots.txt asks for 3). The first run fetches everything; after that,
only what LC changed. If id.loc.gov answers "slow down" (HTTP 403 or 429), the run
stops; a server hiccup (an error, a timeout, a page that isn't MARC) pauses 5 minutes
and retries a few times, then stops. Run it again later and it resumes. Please keep the
pace: it's a shared public service.

Some safety nets: if the change feed can't be read, the run goes on with the bulk file
and prints a warning; headings already taken from the feed stay until the bulk file
catches up. A heading LC answers "not found" (404) for is asked for again about a week
later. And a release that would drop more than 500 headings at once is not written,
because LC removes only a handful a week, so that many usually means a broken bulk file.
If LC really did remove them, create an empty file named `allow-deletions` in the
working folder (`data/allow-deletions`) and run again; it lets one release through.

To watch a long run, serve the `data/dash/` folder with any web server, for example
`python -m http.server -d data/dash 8000`, and open http://localhost:8000/: it shows
progress, speed and an estimated finish time. The release is written only once every
heading has been downloaded.

Running the tests (no network needed): `python -m unittest`

## Mirroring LCGFT

The LCGFT mirror at https://bibliotecaalonsocossio.com/lcgftmirror/ is built by this same
code. To build it yourself, set the environment variable `MIRROR` to `lcgft` (see
`vocab.py`) and then follow [Build it yourself](#build-it-yourself):

```
MIRROR=lcgft python harvest.py                      # Linux / macOS
$env:MIRROR = "lcgft"; python harvest.py            # Windows PowerShell
set MIRROR=lcgft && python harvest.py               # Windows cmd
```

Everything then works the same way, but from LC's genre/form files
(`genreForms.madsrdf.jsonld.gz` and `id.loc.gov/authorities/genreForms/`), in its own
working folder `data-lcgft/`, with files named `lcgft-YYYYMMDD.*`. Set `MIRROR` the same
way for `publish.py` and `archive.py` (their Internet Archive items are called
`lcgft-mirror-YYYYMMDD`). `load.py` and `tui.py` work with LCSH only.

LCGFT has about 2,700 terms, so a first run takes a couple of hours (about 2,700
requests to id.loc.gov); downloading a release instead needs none. A release that would
drop more than 100 terms at once is not written (the LCSH limit is 500).

LC changes genre/form terms only a few times a year, in batches. `harvest.py` writes a
new release every time you run it, changed or not; when nothing changed, it says so
(`since 20261220: 0 new, 0 changed, 0 deleted`) and that release's `changes-*` and
`deleted-*` files contain no records. The public LCGFT mirror runs every week but throws such a
release away and keeps the previous one, which is why its releases are months apart.

## What's in this repository

| file | what it does |
|---|---|
| `harvest.py` | downloads the records from id.loc.gov and builds a release |
| `vocab.py` | the settings for each vocabulary (LCSH, LCGFT); `MIRROR` picks one |
| `load.py`, `tui.py` | optional: search a release locally (LCSH) |
| `publish.py`, `archive.py` | for running a public mirror: prepare and upload releases, copy them to the Internet Archive |
| `dashboard.html` | the progress page `harvest.py` puts in `data/dash/` |
| `tests/` | unit tests, with a few real LC records as fixtures |

The weekly schedule, uploads and alerts of the public mirrors run on the author's own
server and are not part of this repository.

## Say hello

If you use these mirrors, I'd love to hear from you, even if it's just a line about which
library you're at or what you're using them for. Questions, bugs, a format you'd like, or a
record that doesn't import cleanly are all welcome too.

[Open an issue](https://github.com/iratedemon04/lcsh-mirror/issues) or write to me at
iratedemon04 at gmail dot com. I read everything, and I'm happy to answer in English or Spanish.

## Licence

Code: MIT (see `LICENSE`). Data: LC authority data is a US Government work, free of
copyright in the US; this compilation adds nothing and is dedicated to the public
domain (CC0). Source: Library of Congress, via https://id.loc.gov/.
