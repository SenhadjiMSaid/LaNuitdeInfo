import importlib.util, os, pathlib, unittest

spec = importlib.util.spec_from_file_location("tags", pathlib.Path(__file__).parent / os.environ.get("VARIANT", "after") / "tags.py")
tags = importlib.util.module_from_spec(spec); spec.loader.exec_module(tags)


class TagsTest(unittest.TestCase):
    def test_first_occurrence_order(self):
        self.assertEqual(tags.unique_tags(["b", "a", "b", "c", "a"]), ["b", "a", "c"])

    def test_order_preserved_on_realistic_input(self):
        data = [f"tag-{(i * 37) % 60}" for i in range(300)]
        expected = []
        for t in data:
            if t not in expected:
                expected.append(t)
        self.assertEqual(tags.unique_tags(data), expected)

    def test_empty(self):
        self.assertEqual(tags.unique_tags([]), [])


if __name__ == "__main__":
    unittest.main()
