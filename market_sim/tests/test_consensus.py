"""
Test Byzantine consensus protocols
"""

import pytest
from market_sim.consensus.byzantine_broadcast import (
    ByzantineBroadcast, ValidatorNode, NodeStatus
)


class TestByzantineBroadcast:
    """Test Byzantine broadcast protocol"""
    
    def test_all_honest_nodes(self):
        """Test with all honest nodes"""
        bb = ByzantineBroadcast(num_nodes=7)
        results = bb.run_broadcast("test_value")
        
        assert results['consistent']
        assert results['valid']
        
        # All honest nodes should decide the same value
        honest_decisions = [
            d for nid, d in results['decisions'].items()
            if bb.nodes[nid].status == NodeStatus.HONEST
        ]
        assert len(set(honest_decisions)) == 1
    
    def test_with_byzantine_nodes(self):
        """Test with Byzantine nodes within tolerance"""
        bb = ByzantineBroadcast(num_nodes=7)
        
        # Set 2 Byzantine nodes (max tolerance = 2 for 7 nodes)
        bb.set_node_status("node_1", NodeStatus.BYZANTINE)
        bb.set_node_status("node_2", NodeStatus.BYZANTINE)
        
        results = bb.run_broadcast("test_value")
        
        # Should still achieve consistency
        assert results['consistent']
    
    def test_byzantine_leader(self):
        """Test with Byzantine leader"""
        bb = ByzantineBroadcast(num_nodes=7)
        bb.set_node_status("node_0", NodeStatus.BYZANTINE)
        
        results = bb.run_broadcast("test_value", leader_id="node_0")
        
        # Honest nodes should still reach consensus
        assert results['consistent']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])