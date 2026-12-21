import gzip
import hashlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import harvest  # noqa: E402
import publish  # noqa: E402
from tests.test_harvest import make_release  # noqa: E402


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.release = os.path.join(self.tmp.name, "release")
        self.out = os.path.join(self.tmp.name, "publish", "lcsh")

    def tearDown(self):
        self.tmp.cleanup()

    def make_release(self, date):
        make_release(self.tmp.name, date)

    def test_stage_writes_what_the_page_reads(self):
        self.make_release("20261024")
        publish.stage(self.release, self.out)
        with open(os.path.join(self.out, "latest.json"), encoding="utf-8") as fh:
            r = json.load(fh)
        self.assertEqual(r["date"], "20261024")
        self.assertEqual(r["count"], 3)
        self.assertEqual([f["name"] for f in r["files"]],
                         ["lcsh-20261024.mrc.gz", "lcsh-20261024.mrcxml.gz", "manifest-20261024.csv.gz"])
        for f in r["files"]:
            p = os.path.join(self.out, f["name"])
            self.assertEqual(os.path.getsize(p), f["size"])
            with open(p, "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), f["sha256"])
        # gz decompresses to the original, and latest copies match the dated ones
        with gzip.open(os.path.join(self.out, "lcsh-latest.mrc.gz"), "rb") as fh, \
                open(os.path.join(self.release, "lcsh-20261024.mrc"), "rb") as orig:
            self.assertEqual(fh.read(), orig.read())
        # the name stored in the gzip header is what 7-Zip/Windows extract to
        with open(os.path.join(self.out, "lcsh-20261024.mrc.gz"), "rb") as fh:
            head = fh.read(64)
        self.assertTrue(head[3] & 8)
        self.assertEqual(head[10:head.index(b"\0", 10)], b"lcsh-20261024.mrc")

    def test_static_pages_feed_and_listing(self):
        import xml.etree.ElementTree as ET
        for d in ("20261024", "20261031"):
            self.make_release(d)
            publish.stage(self.release, self.out)
        read = lambda n: open(os.path.join(self.out, n), encoding="utf-8").read()
        self.assertIn("2026-10-31, 3 records.", read("current.en.html"))
        self.assertIn("3 registros", read("current.es.html"))
        self.assertIn("/lcshmirror/lcsh/lcsh-20261031.mrc.gz", read("current.en.html"))
        self.assertIn("2026-10-24", read("previous.en.html"))
        self.assertNotIn("lcsh-20261024", read("current.en.html"))
        self.assertIn("Since the 2026-10-24 release: 0 new, 0 changed, 0 deleted.", read("current.en.html"))
        self.assertIn("changes-20261031.mrc.gz", read("current.en.html"))
        self.assertIn("eliminados, CSV", read("current.es.html"))
        self.assertIn("Current release: 2026-10-31, 3 records", read("README.txt"))
        feed = ET.fromstring(read("releases.atom"))
        self.assertEqual(len(feed.findall("{http://www.w3.org/2005/Atom}entry")), 2)
        listing = read("index.html")
        self.assertIn("Index of /lcshmirror/lcsh/", listing)
        for f in ("lcsh-20261031.mrc.gz", "README.txt", "releases.atom", "SHA256SUMS"):
            self.assertIn(f'href="{f}"', listing)
        self.assertNotIn("current.en.html", listing)

    def test_counter_is_one_plain_line(self):
        self.assertEqual(publish.stats("en", 468352, [["2026-10-14", "468211", "", "468211"]]),
                         "<p>468,352 headings.</p>\n")
        h = [["2026-10-14", "468211", "", "468211"], ["2026-11-04", "468360", "149", "206"],
             ["2026-11-11", "468400", "40", "70"]]
        self.assertEqual(publish.stats("en", 468400, h),
                         "<p>468,400 headings. Since 2026-10-14, when this mirror started counting: +189 net (6.8 a day), "
                         "276 new or changed (9.9 a day).</p>\n")
        self.assertIn("276 nuevos o modificados (9.9 al día)", publish.stats("es", 468400, h))

    def test_keeps_only_the_newest_releases(self):
        dates = ["20261003", "20261010", "20261017", "20261024", "20261031"]
        for d in dates:
            self.make_release(d)
            publish.stage(self.release, self.out)
        staged = {f.split("-")[1][:8] for f in os.listdir(self.out) if f.startswith("lcsh-2")}
        self.assertEqual(staged, set(dates))                           # server keeps up to KEEP_PUBLISHED
        kept = {f.split("-")[1][:8] for f in os.listdir(self.release) if f.startswith("lcsh-")}
        self.assertEqual(kept, set(dates[-publish.KEEP:]))             # local uncompressed: only KEEP
        with open(os.path.join(self.out, "latest.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["date"], "20261031")
        with open(os.path.join(self.out, "releases.json"), encoding="utf-8") as fh:
            rel = json.load(fh)
        self.assertEqual([r["date"] for r in rel], sorted(dates, reverse=True))
        self.assertTrue(all(r["count"] == 3 and len(r["files"]) in (3, 7) for r in rel))
        with open(os.path.join(self.out, "previous.en.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertEqual(page.count("<h3>"), publish.SHOW_PREVIOUS)   # 4 previous, 3 shown
        self.assertIn("Older releases", page)

    def test_server_retention_limit(self):
        old, publish.KEEP_PUBLISHED = publish.KEEP_PUBLISHED, 2
        try:
            for d in ("20261017", "20261024", "20261031"):
                self.make_release(d)
                publish.stage(self.release, self.out)
        finally:
            publish.KEEP_PUBLISHED = old
        staged = {f.split("-")[1][:8] for f in os.listdir(self.out) if f.startswith("lcsh-2")}
        self.assertEqual(staged, {"20261024", "20261031"})


if __name__ == "__main__":
    unittest.main()
