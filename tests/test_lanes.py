import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.lanes import (KaggleClient, full_slug, is_terminal, output_path,
                       push_payload, status_path)


class SlugTests(unittest.TestCase):
    def test_bare_slug_gets_owner(self):
        self.assertEqual(full_slug("alice", "lane-1"), "alice/lane-1")

    def test_foreign_owner_rejected(self):
        with self.assertRaises(ValueError):
            full_slug("alice", "bob/lane-1")

    def test_query_form_paths(self):
        self.assertIn("userName=alice", status_path("alice", "lane-1"))
        self.assertIn("kernelSlug=lane-1", output_path("alice", "lane-1"))


class PayloadTests(unittest.TestCase):
    def test_private_cpu_by_default(self):
        p = push_payload("alice", "lane-1", "print(1)")
        self.assertTrue(p["isPrivate"])
        self.assertFalse(p["enableGpu"])
        self.assertNotIn("machineShape", p)

    def test_gpu_shape(self):
        p = push_payload("alice", "lane-1", "print(1)", gpu=True)
        self.assertTrue(p["enableGpu"])
        self.assertIn("machineShape", p)


class WaitTests(unittest.TestCase):
    def test_terminal_states(self):
        for s in ["complete", "error", "cancelAcknowledged"]:
            self.assertTrue(is_terminal(s))
        self.assertFalse(is_terminal("running"))

    def test_wait_polls_until_terminal(self):
        replies = iter([(200, {"status": "running"}), (200, {"status": "complete"})])
        client = KaggleClient("alice", transport=lambda m, p, payload=None: next(replies))
        self.assertEqual(client.wait("lane-1", sleep=lambda _: None), "complete")


if __name__ == "__main__":
    unittest.main()
