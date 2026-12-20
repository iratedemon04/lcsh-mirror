"""
Which Library of Congress vocabulary this run mirrors. The same code mirrors LCSH
(the default) and LC Genre/Form Terms; pick one with the MIRROR environment variable:

    python harvest.py                 # LCSH, working folder data/
    MIRROR=lcgft python harvest.py    # LCGFT, working folder data-lcgft/

It is read once, at import, so harvest.py, publish.py and archive.py always agree.
"""
import os
from types import SimpleNamespace

VOCABS = {
    "lcsh": SimpleNamespace(
        key="lcsh",                     # file prefix: lcsh-YYYYMMDD.mrc
        name="LCSH",
        title="LCSH MARC mirror",
        long="Library of Congress Subject Headings",
        every="Every Library of Congress Subject Heading",
        scheme="subjects",              # id.loc.gov/authorities/<scheme>/...
        prefix="sh",                    # LCCN prefix of a record
        page="/lcshmirror/",
        data="data",
        min_census=1000,                # a bulk file listing fewer is refused
        max_deleted=500,                # a release dropping more is not written
        item="heading",
        cadence="rebuilt weekly",
        releases="Weekly releases",
        unit={"en": "headings", "es": "encabezamientos"},
        keywords=["LCSH", "Library of Congress Subject Headings"],
    ),
    "lcgft": SimpleNamespace(
        key="lcgft",
        name="LCGFT",
        title="LCGFT MARC mirror",
        long="Library of Congress Genre/Form Terms",
        every="Every Library of Congress Genre/Form Term",
        scheme="genreForms",
        prefix="gf",
        page="/lcgftmirror/",
        data="data-lcgft",
        min_census=1000,                # 2,681 terms in December 2026
        max_deleted=100,
        item="term",
        # few changes a year: the weekly run publishes only when something changed (lcsh-weekly.sh)
        cadence="checked weekly, rebuilt when LC changes something",
        releases="Releases",
        unit={"en": "terms", "es": "términos"},
        keywords=["LCGFT", "Library of Congress Genre/Form Terms", "genre/form terms"],
    ),
}

name = os.environ.get("MIRROR", "lcsh").strip().lower() or "lcsh"   # cmd's "set MIRROR=lcgft && ..." keeps the space
if name not in VOCABS:
    raise SystemExit(f"MIRROR={name!r}: expected one of {', '.join(VOCABS)}")
V = VOCABS[name]
