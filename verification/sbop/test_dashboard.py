"""Offline dashboard tests reuse SBOP fixtures and the production validator."""
from html.parser import HTMLParser
from unittest.mock import patch

from jsonschema import ValidationError

import dashboard
import generate as g
import test_sbop


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.links = []
        self.tags = set()
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        fields = dict(attrs)
        if "id" in fields:
            self.ids.add(fields["id"])
        if tag == "a":
            self.links.append(fields["href"])


@patch.object(g, "check_pass")
class DashboardTest(test_sbop.BundleFixture):
    def test_passing_offline_report(self, checker):
        data = self.fixture()
        html = dashboard.build(self.folder).read_text()
        page = Page(html)
        self.assertTrue(set(data["requirements"]) <= page.ids)
        self.assertTrue(all(h.startswith("#") and h[1:] in page.ids for h in page.links))
        self.assertTrue({"log-" + name for name in g.COMMANDS} <= page.ids)
        self.assertIn(data["commit"], html)
        self.assertIn(data["java_lean_equivalence"], html)
        self.assertIn("<b>12</b>" + dashboard.badge("PASS"), html)
        self.assertEqual(html.count("Tests only"), 3)
        self.assertNotIn("<script", html)
        self.assertNotIn("https:", html)

    def test_rejection_matches_model_scope(self, checker):
        self.fixture(replay=(1, "rejected"))
        html = dashboard.build(self.folder).read_text()
        self.assertIn("<strong>Release</strong>" + dashboard.badge("FAIL"), html)
        self.assertIn("<b>1</b>" + dashboard.badge("FAIL"), html)
        for i in range(1, 8):
            row = html.split(f'id="REQ-00{i}"')[1].split("</summary>")[0]
            self.assertIn(dashboard.badge("FAIL" if i <= 3 else "PASS"), row)

    def test_missing_checker(self, checker):
        self.fixture(replay=(2, "unavailable"))
        html = dashboard.build(self.folder).read_text()
        self.assertIn("<strong>Release</strong>" + dashboard.badge("NOT_RUN"), html)
        self.assertIn("<b>1</b>" + dashboard.badge("NOT_RUN"), html)

    def test_release_error_and_untrusted_log(self, checker):
        self.fixture(pit=(1, '</pre><script>alert(1)</script><img src="bad">'))
        html = dashboard.build(self.folder).read_text()
        self.assertIn("<strong>Release</strong>" + dashboard.badge("ERROR"), html)
        self.assertIn("&lt;script&gt;", html)
        self.assertFalse({"script", "img"} & Page(html).tags)
        self.assertEqual(html.count(dashboard.badge("PASS") + "</summary>"), 18)

    def test_reject_stale_and_remove_previous_output(self, checker):
        data = self.fixture()
        output = dashboard.build(self.folder)
        g.write(self.folder / "sbop.json", dict(data, commit="0" * 40))
        with self.assertRaisesRegex(ValueError, "stale SBOP"):
            dashboard.build(self.folder)
        self.assertFalse(output.exists())

    def test_reject_invalid_summary_and_missing_gate(self, checker):
        data = self.fixture()
        g.write(self.folder / "sbop.json", dict(data, status="FAIL"))
        with self.assertRaisesRegex(ValueError, "contradicts"):
            dashboard.build(self.folder)
        del data["gates"]["model"]
        g.write(self.folder / "sbop.json", data)
        with self.assertRaises(ValidationError):
            dashboard.build(self.folder)

    def test_mask_credentials_after_hash_validation(self, checker):
        log = '-Djavax.net.ssl.trustStorePassword="example value"\nAuthorization: Bearer example'
        self.fixture(pit=(1, log))
        html = dashboard.build(self.folder).read_text()
        self.assertNotIn("example", html)
        self.assertEqual(html.count("[redacted]"), 2)
        self.assertEqual((self.folder / "pit/output.log").read_text(), log)
        self.assertEqual(g.validate(self.folder), "ERROR")

    def test_reject_modified_log(self, checker):
        self.fixture()
        (self.folder / "oracle/output.log").write_text("replaced")
        with self.assertRaisesRegex(ValueError, "changed oracle"):
            dashboard.build(self.folder)
