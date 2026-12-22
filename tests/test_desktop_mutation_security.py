"""Security regression tests for AI-driven desktop file operations."""

import unittest
from unittest.mock import patch

from actions import desktop as module


class FakePlayer:
    def __init__(self, approved):
        self.approved = approved
        self.prompts = []
        self.logs = []

    def confirm_action(self, title, message):
        self.prompts.append((title, message))
        return self.approved

    def write_log(self, message):
        self.logs.append(message)


class DesktopMutationApprovalTests(unittest.TestCase):
    def test_file_mutation_is_blocked_without_approval_channel(self):
        result = module.desktop_control({"action": "clean"})
        self.assertIn("explicit user approval is unavailable", result)

    def test_file_mutation_is_blocked_when_user_denies(self):
        player = FakePlayer(False)
        with patch.object(module, "clean_desktop") as clean:
            result = module.desktop_control({"action": "clean"}, player=player)

        self.assertIn("User did not approve", result)
        clean.assert_not_called()
        self.assertEqual(len(player.prompts), 1)

    def test_file_mutation_runs_only_after_user_approval(self):
        player = FakePlayer(True)
        with patch.object(module, "clean_desktop", return_value="archived") as clean:
            result = module.desktop_control({"action": "clean"}, player=player)

        self.assertEqual(result, "archived")
        clean.assert_called_once_with()
        self.assertEqual(len(player.prompts), 1)

    def test_read_only_desktop_listing_needs_no_approval(self):
        with patch.object(module, "list_desktop", return_value="listing") as listing:
            result = module.desktop_control({"action": "list"})

        self.assertEqual(result, "listing")
        listing.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
