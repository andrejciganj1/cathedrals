"""Licence rules of the third-party asset lock (tools/cc0.py); stdlib only."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cc0  # noqa: E402  (tools/cc0.py)


def lock(**assets):
    return {"assets": {n: dict(a, derivatives={}) for n, a in assets.items()}}


PAGE = "https://example.org/asset"


class TestWorks(unittest.TestCase):
    def test_every_work_is_listed_with_a_title_and_a_licence(self):
        l = lock(church_bricks_02={"licence": "CC0-1.0", "page": PAGE, "authors": ["R"], "source": "Poly Haven"},
                 altarpiece={"kind": "image", "licence": "public-domain", "page": PAGE, "pd_basis": "x",
                             "object": "The Vision", "date": "1620", "authors": ["P"]})
        icons = {"assets": {"i": {"licence": "public-domain", "page": PAGE, "authors": ["T"],
                                  "work": {"subject": "Christ", "date": "c. 1399"}}}}
        sculpture = {"assets": {"s": {"licence": "public-domain", "page": PAGE, "title": "Cast", "work_date": "c. 1240",
                                      "work": {"title": "Dommedag"}}}}
        people = {"inputs": {"mpfb": {"licence": "GPL-3.0-or-later", "page": PAGE, "authors": "M"}}}
        w = cc0.works(l, icons, sculpture, people)
        self.assertEqual([e["title"] for e in w["materials"]], ["Church Bricks 02"])
        self.assertEqual([(e["title"], e["date"]) for e in w["artworks"]], [("Christ", "c. 1399"), ("The Vision", "1620")])
        self.assertEqual(w["artworks"][1]["licence"], cc0.LICENCE_NAMES["public-domain"])
        self.assertEqual((w["sculpture"][0]["title"], w["sculpture"][0]["date"]), ("Cast", "c. 1240"))
        self.assertEqual((w["people"][0]["authors"], w["people"][0]["licence"], w["people"][0]["licenceUrl"]),
                         (["M"], "GPL-3.0-or-later", ""))

    def test_committed_works_have_titles_and_no_em_dash(self):
        w = cc0.load_credits()["works"]
        for k, entries in w.items():
            for e in entries:
                self.assertTrue(e["title"] and e["licence"] and e["source"], (k, e))
                self.assertNotIn("\u2014", json.dumps(e, ensure_ascii=False), (k, e))


class TestLicences(unittest.TestCase):
    def test_cc0_and_public_domain_need_no_credit(self):
        l = lock(a={"licence": "CC0-1.0", "page": PAGE},
                 b={"licence": "public-domain", "page": PAGE, "pd_basis": "painter died 1455; faithful photo"})
        self.assertEqual(cc0.verify(l), [])
        self.assertEqual(cc0.verify(l, publish=True, shown=cc0.credits(l)), [])
        self.assertEqual(cc0.needs_credit(l), [])

    def test_by_and_by_sa_need_authors(self):
        for lic in ("CC-BY-4.0", "CC-BY-SA-3.0"):
            with self.subTest(lic=lic):
                self.assertEqual(cc0.verify(lock(a={"licence": lic, "page": PAGE, "authors": ["X"]})), [])
                self.assertTrue(cc0.verify(lock(a={"licence": lic, "page": PAGE})))

    def test_publish_needs_a_complete_credit_that_the_game_shows(self):
        periods = ["romanesque", "gothic"]
        base = {"licence": "CC-BY-SA-4.0", "page": PAGE, "authors": ["X"]}
        full = dict(base, title="Altar frontal", used_by=["romanesque"])

        def errs(a, shown=None):
            l = lock(a=a)
            return cc0.verify(l, publish=True, shown=cc0.credits(l) if shown is None else shown, periods=periods)

        self.assertEqual(errs(full), [])
        self.assertTrue(any("title" in e for e in errs(dict(base, used_by=["romanesque"]))))
        self.assertTrue(any("used_by" in e for e in errs(dict(base, title="Altar frontal"))))
        self.assertTrue(any("unknown period" in e for e in errs(dict(full, used_by=["rococo"]))))
        self.assertTrue(any("em dash" in e for e in errs(dict(full, title="Altar \u2014 frontal"))))
        # the committed file must be the one the lock gives
        self.assertTrue(any("credits.json" in e for e in errs(full, shown={"note": "", "periods": {}})))

    def test_a_titled_public_domain_artwork_is_listed(self):
        l = {"assets": {"fresco": {"kind": "image", "licence": "public-domain", "authors": ["A"], "page": "p",
                                   "title": "A fresco, about 1123", "used_by": ["romanesque"]},
                        "plain": {"licence": "CC0-1.0"}}}
        self.assertEqual(cc0.credited(l), ["fresco"])
        got = cc0.credits(l)["periods"]["romanesque"]
        self.assertEqual([(e["title"], e["licence"], e["shareAlike"]) for e in got],
                         [("A fresco, about 1123", "public domain", False)])
        self.assertEqual(cc0.credit_errors(l, ["romanesque"]), [])
        del l["assets"]["fresco"]["used_by"]
        self.assertTrue(cc0.credit_errors(l, ["romanesque"]))

    def test_credits_per_period(self):
        l = lock(b={"licence": "CC-BY-4.0", "page": PAGE + "/b", "authors": ["Y", "Z"], "title": "Tapestry",
                    "used_by": ["gothic", "romanesque"]},
                 a={"licence": "CC-BY-SA-3.0", "page": PAGE + "/a", "authors": ["X"], "title": "Altar frontal",
                    "used_by": ["romanesque"]},
                 c={"licence": "CC0-1.0", "page": PAGE, "used_by": ["gothic"]})
        got = cc0.credits(l, sculpture={"assets": {}})["periods"]
        self.assertEqual(list(got), ["gothic", "romanesque"])
        self.assertEqual([e["title"] for e in got["romanesque"]], ["Altar frontal", "Tapestry"])
        self.assertEqual(got["romanesque"][0], {
            "title": "Altar frontal", "authors": ["X"], "licence": "CC BY-SA 3.0",
            "licenceUrl": "https://creativecommons.org/licenses/by-sa/3.0/", "source": PAGE + "/a",
            "shareAlike": True})
        self.assertEqual([e["shareAlike"] for e in got["gothic"]], [False])  # CC0 needs no credit

    def test_public_domain_needs_basis(self):
        self.assertTrue(cc0.verify(lock(a={"licence": "public-domain", "page": PAGE})))

    def test_nd_and_unknown_licences_refused(self):
        for lic in ("CC-BY-ND-4.0", "CC-BY-NC-ND-4.0", "free to use", None):
            with self.subTest(lic=lic):
                self.assertTrue(cc0.verify(lock(a={"licence": lic, "page": PAGE, "authors": ["X"]})))

    def test_nc_allowed_with_a_credit(self):
        for lic, share in (("CC-BY-NC-4.0", False), ("CC-BY-NC-SA-4.0", True), ("CC-BY-NC-3.0", False)):
            with self.subTest(lic=lic):
                a = {"licence": lic, "page": PAGE, "authors": ["X"], "title": "Scan", "used_by": ["gothic"]}
                self.assertEqual(cc0.verify(lock(a=a)), [])
                self.assertTrue(cc0.verify(lock(a={**a, "authors": []})))  # the credit needs its authors
                self.assertEqual(cc0.needs_credit(lock(a=a)), ["a"])
                self.assertEqual(cc0.credits(lock(a=a))["periods"]["gothic"][0]["shareAlike"], share)

    def test_every_asset_needs_a_page(self):
        self.assertTrue(cc0.verify(lock(a={"licence": "CC0-1.0"})))

    def test_current_lock_passes_publish(self):
        self.assertEqual(cc0.verify(publish=True), [])


if __name__ == "__main__":
    unittest.main()
