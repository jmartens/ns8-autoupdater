import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.modules.setdefault("agent", MagicMock())
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "imageroot", "pypkg")))

from autoupdater_helpers import get_cluster_role, is_leader_managing_cluster

class TestClusterRoleDetection(unittest.TestCase):
    def test_detects_initial_leader_node_1(self):
        rdb = MagicMock()
        rdb.hget.return_value = "1"
        is_leader, leader_id = get_cluster_role(rdb, local_node_id="1")
        self.assertTrue(is_leader)
        self.assertEqual(leader_id, "1")

    def test_detects_promoted_leader_node_2(self):
        rdb = MagicMock()
        rdb.hget.return_value = "2"

        is_leader_n1, leader_id = get_cluster_role(rdb, local_node_id="1")
        self.assertFalse(is_leader_n1)
        self.assertEqual(leader_id, "2")

        is_leader_n2, _ = get_cluster_role(rdb, local_node_id="2")
        self.assertTrue(is_leader_n2)

    @patch("subprocess.run")
    def test_fallback_to_cluster_service_when_redis_empty(self, mock_run):
        rdb = MagicMock()
        rdb.hget.return_value = None
        mock_run.return_value = MagicMock(returncode=0)

        is_leader, leader_id = get_cluster_role(rdb, local_node_id="3")
        self.assertTrue(is_leader)
        self.assertEqual(leader_id, "3")

    def test_is_leader_managing_cluster(self):
        envs = {
            "module/autoupdater1/environment": {
                "NODE_ID": "1",
                "NS8_UPDATES": "False",
                "NS8_UPDATE_SCOPE": "all_nodes",
            },
            "module/autoupdater2/environment": {
                "NODE_ID": "2",
                "NS8_UPDATES": "True",
                "NS8_UPDATE_SCOPE": "all_nodes",
            },
        }
        rdb = MagicMock()
        rdb.scan_iter.side_effect = lambda _pattern: iter(envs.keys())
        rdb.hgetall.side_effect = envs.get

        self.assertTrue(is_leader_managing_cluster(rdb, leader_node_id="2"))
        self.assertFalse(is_leader_managing_cluster(rdb, leader_node_id="1"))

if __name__ == "__main__":
    unittest.main()
