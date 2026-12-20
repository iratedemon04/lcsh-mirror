"""The same pipeline run for LC Genre/Form Terms (MIRROR=lcgft). Offline, no network."""
import csv
import gzip
import importlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import archive  # noqa: E402
import harvest  # noqa: E402
import publish  # noqa: E402
import vocab  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), "fixtures")
GF = "gf2014026377"          # Humorous fiction
with open(os.path.join(FIX, GF + ".xml"), "rb") as _fh:
    RECORD = _fh.read()


def switch(name):
    """Re-import the modules for another vocabulary (they read MIRROR once, at import)."""
    if name:
        os.environ["MIRROR"] = name
    else:
        os.environ.pop("MIRROR", None)
    for m in (vocab, harvest, publish, archive):
        importlib.reload(m)


def write_dump(path, ids):
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        for i in ids:
            fh.write(json.dumps({"@graph": [
                {"@id": f"http://id.loc.gov/authorities/genreForms/{i}", "@type": ["madsrdf:Authority", "madsrdf:GenreForm"]},
                {"@id": "_:b1", "@type": "ri:RecordInfo", "ri:recordChangeDate": {"@value": "2026-07-17T00:00:00"}},
            ]}) + "\n")


class LcgftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        switch("lcgft")

    @classmethod
    def tearDownClass(cls):
        switch(None)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_uses_lcs_genre_form_addresses(self):
        self.assertEqual(harvest.DUMP, "https://id.loc.gov/download/authorities/genreForms.madsrdf.jsonld.gz")
        self.assertEqual(harvest.RECORD.format(GF), f"https://id.loc.gov/authorities/genreForms/{GF}.marcxml.xml")
        self.assertEqual(harvest.FEED.format(1), "https://id.loc.gov/authorities/genreForms/feed/1")
        self.assertIn("/lcgftmirror/", harvest.UA)
        self.assertIsNone(harvest.ID.search("http://id.loc.gov/authorities/subjects/sh85076432"))

    def test_feed_keeps_only_genre_form_terms(self):
        page = (b"<feed><entry><id>info:lc/authorities/genreForms/gf2025026010</id><updated>2026-12-10T00:00:00</updated></entry>"
                b"<entry><id>info:lc/authorities/subjects/sh85076432</id><updated>2026-12-09T00:00:00</updated></entry>"
                b"<entry><id>info:lc/authorities/genreForms/gf2011026157</id><updated>2025-06-16T00:00:00</updated></entry></feed>")
        got = harvest.read_feed("2026-07-10", getter=lambda url: (200, page), sleep=lambda s: None)
        self.assertEqual(got, [("gf2025026010", "2026-12-10")])

    def build(self, date):
        c = harvest.connect(self.data)
        write_dump(os.path.join(self.data, harvest.DUMP_FILE), [GF] + [f"gf9{n:07d}" for n in range(1000)])
        harvest.census(c, self.data, fetch_dump=None, feed=lambda since: [])
        harvest.fetch(c, self.data, getter=lambda i: (200, RECORD) if i == GF else (404, b""), sleep=lambda s: None)
        self.assertTrue(harvest.build(c, os.path.join(self.data, "release"), date=date))
        c.close()

    def test_release_publish_and_archive_are_named_for_lcgft(self):
        self.build("20261218")
        release = os.path.join(self.data, "release")
        self.assertIn("lcgft-20261218.mrc", os.listdir(release))
        with open(os.path.join(release, "manifest-20261218.csv"), encoding="utf-8-sig") as fh:
            self.assertEqual(list(csv.reader(fh))[1], [GF, "20261210163401.2", "Humorous fiction"])

        out = os.path.join(self.data, "publish", "lcgft")
        publish.stage(release, out)
        names = os.listdir(out)
        self.assertIn("lcgft-latest.mrc.gz", names)
        self.assertIn("lcgft-latest.mrcxml.gz", names)
        with open(os.path.join(out, "current.en.html"), encoding="utf-8") as fh:
            self.assertIn('href="/lcgftmirror/lcgft/lcgft-20261218.mrc.gz"', fh.read())
        with open(os.path.join(out, "stats.es.html"), encoding="utf-8") as fh:
            self.assertIn("1 términos", fh.read())
        with open(os.path.join(out, "README.txt"), encoding="utf-8") as fh:
            readme = fh.read()
        self.assertIn("LCGFT MARC mirror: https://bibliotecaalonsocossio.com/lcgftmirror/", readme)
        self.assertIn("Every Library of Congress Genre/Form Term", readme)
        self.assertIn("checked weekly, rebuilt when LC changes something.", readme)
        with open(os.path.join(out, "releases.atom"), encoding="utf-8") as fh:
            self.assertIn("<title>LCGFT release 2026-12-18", fh.read())

        self.assertEqual(archive.identifier("20261218"), "lcgft-mirror-20261218")
        meta = archive.metadata({"date": "20261218", "count": 1})
        self.assertEqual(meta["title"], "LCGFT MARC mirror 2026-12-18: Library of Congress Genre/Form Terms")
        self.assertEqual(meta["source"], "https://id.loc.gov/authorities/genreForms.html")
        self.assertIn("Releases: https://bibliotecaalonsocossio.com/lcgftmirror/", meta["description"])
        self.assertTrue(archive.OUT.endswith(os.path.join("data-lcgft", "publish", "lcgft")))


class SettingTests(unittest.TestCase):
    def test_tolerates_the_space_windows_cmd_leaves(self):
        try:
            switch("LCGFT ")              # set MIRROR=LCGFT && python harvest.py
            self.assertEqual(vocab.V.key, "lcgft")
        finally:
            switch(None)


class DefaultIsLcshTests(unittest.TestCase):
    def test_without_mirror_set_everything_is_lcsh(self):
        self.assertNotIn("MIRROR", os.environ)
        self.assertEqual(harvest.DUMP, "https://id.loc.gov/download/authorities/subjects.madsrdf.jsonld.gz")
        self.assertEqual(harvest.UA, "lcsh-mirror/1.0 (+https://bibliotecaalonsocossio.com/lcshmirror/)")
        self.assertEqual(publish.URL, "/lcshmirror/lcsh/")
        self.assertEqual(archive.identifier("20261218"), "lcsh-mirror-20261218")


if __name__ == "__main__":
    unittest.main()
