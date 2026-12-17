import unittest
from html.parser import HTMLParser
from pathlib import Path


PAGE = Path(__file__).resolve().parents[1] / "src" / "todo" / "index.html"


class TodoPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.external_assets = []
        self.elements_by_id = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.append((tag, attributes))
        if tag in {"script", "link"} and (
            attributes.get("src") or attributes.get("href")
        ):
            self.external_assets.append(attributes)
        if "id" in attributes:
            self.elements_by_id[attributes["id"]] = (tag, attributes)


class TodoPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PAGE.read_text(encoding="utf-8")
        cls.parser = TodoPageParser()
        cls.parser.feed(cls.page)

    def test_is_a_standalone_page_with_the_todo_controls(self):
        self.assertIn("<title>My to-do list</title>", self.page)
        self.assertEqual(self.parser.external_assets, [])
        self.assertEqual(self.parser.elements_by_id["task-form"][0], "form")
        self.assertEqual(self.parser.elements_by_id["task-input"][0], "input")
        self.assertEqual(self.parser.elements_by_id["task-list"][0], "ul")
        self.assertIn(("button", {
            "class": "add-button",
            "type": "submit",
        }), self.parser.tags)

    def test_add_requires_a_nonempty_trimmed_title(self):
        self.assertIn('const title = input.value.trim();', self.page)
        self.assertRegex(self.page, r"if\s*\(!title\)\s*\{")
        self.assertIn("tasks.push({", self.page)
        self.assertIn("title,", self.page)
        self.assertIn("completed: false", self.page)
        self.assertIn('form.addEventListener("submit"', self.page)

    def test_completion_and_deletion_update_tasks_and_rerender(self):
        self.assertIn('list.addEventListener("change"', self.page)
        self.assertIn("task.completed = checkbox.checked;", self.page)
        self.assertIn('list.addEventListener("click"', self.page)
        self.assertIn("tasks = tasks.filter(task => task.id !== button.dataset.id);",
                      self.page)
        self.assertGreaterEqual(self.page.count("renderTasks();"), 4)
        self.assertIn('checkbox.type = "checkbox";', self.page)
        self.assertIn('deleteButton.textContent = "Delete";', self.page)

    def test_task_changes_are_persisted_and_restored_locally(self):
        self.assertIn('localStorage.setItem(storageKey, JSON.stringify(tasks))',
                      self.page)
        self.assertIn('localStorage.getItem(storageKey)', self.page)
        self.assertIn("JSON.parse(", self.page)
        self.assertIn("typeof task.completed === \"boolean\"", self.page)


if __name__ == "__main__":
    unittest.main()
