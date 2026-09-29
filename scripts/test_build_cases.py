import unittest
from pathlib import Path

from build_cases import AI_COLLECTION, WEB_COLLECTION, Case, render_case, render_index


class CollectionTests(unittest.TestCase):
    def test_web_is_unpublished(self):
        self.assertFalse(WEB_COLLECTION.published)
        self.assertEqual(
            (WEB_COLLECTION.content_root / "index.json").read_text().strip(), "[]"
        )

    def test_web_uses_shared_layout_and_own_links(self):
        case = Case("example", "Example", "Web application", "<p>Example</p>", WEB_COLLECTION)
        page = render_case(case)
        index = render_index([case], WEB_COLLECTION)
        self.assertIn('class="research-article case-page"', page)
        self.assertIn('href="/research/web-findings/"', page)
        self.assertIn('href="/research/web-findings/example/"', index)
        self.assertIn("Web security findings", index)
        self.assertNotIn("AI security findings", page + index)

    def test_ai_route_unchanged(self):
        case = Case("example", "Example", "Agent", "<p>Example</p>")
        self.assertEqual(case.route, "/research/cases/example/")
        self.assertTrue(AI_COLLECTION.published)

    def test_deployment_does_not_expose_web_or_internal_docs(self):
        output = Path(__file__).resolve().parent.parent / "_deploy"
        self.assertTrue(output.is_dir(), "Run build-static.sh before these tests")
        self.assertFalse((output / "research/web-findings").exists())
        self.assertFalse((output / "content").exists())
        for path in list(output.rglob("*.html")) + [output / "sitemap.xml"]:
            self.assertNotIn("/research/web-findings/", path.read_text(), str(path))


if __name__ == "__main__":
    unittest.main()
