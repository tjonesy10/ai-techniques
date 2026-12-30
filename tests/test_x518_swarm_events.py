import unittest

from tools.x518_swarm_events import ARMS, audit, fixture, independent_gold, replay


class SwarmEventReplayTests(unittest.TestCase):
    def test_all_policies_release_exact_current_receipts(self):
        f = fixture(51800)
        expected = independent_gold(f)
        self.assertEqual(len(expected), 66)
        for arm in ARMS:
            with self.subTest(arm=arm):
                counts, accepted = replay(f, arm, expected)
                self.assertEqual(accepted, expected)
                self.assertEqual(counts['revoked'], 6)
                self.assertEqual(audit(f, expected, accepted), 264)

    def test_preflight_prevents_stale_retries_under_lost_notices(self):
        for seed in (51800, 51812):
            f = fixture(seed)
            expected = independent_gold(f)
            scoped, _ = replay(f, 'scoped', expected)
            self.assertGreater(scoped['missing_or_lost_retries'], 0)
            for arm in ('workflow', 'poll'):
                observed, _ = replay(f, arm, expected)
                self.assertEqual(observed.get('stale_retries', 0), 0)
