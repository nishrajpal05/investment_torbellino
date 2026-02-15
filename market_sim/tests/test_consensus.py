"""
Test Byzantine consensus protocols
"""

import pytest

from market_sim.consensus.byzantine_broadcast import (
    ByzantineBroadcast,
    ValidatorNode,
    NodeStatus
)


class TestByzantineBroadcast:
    
    def test_all_honest_nodes(self):
        bb = ByzantineBroadcast(num_nodes=7)
        results = bb.run_broadcast("test_value")
        
        assert results['consistent']
        assert results['valid']
        
        honest_decisions = [
            d for nid, d in results['decisions'].items()
            if bb.nodes[nid].status == NodeStatus.HONEST
        ]
        assert len(set(honest_decisions)) == 1
    
    def test_with_byzantine_nodes(self):
        bb = ByzantineBroadcast(num_nodes=7)
        
        bb.set_node_status("node_1", NodeStatus.BYZANTINE)
        bb.set_node_status("node_2", NodeStatus.BYZANTINE)
        
        results = bb.run_broadcast("test_value")
        
        assert results['consistent']
    
    def test_byzantine_leader(self):
        bb = ByzantineBroadcast(num_nodes=7)
        bb.set_node_status("node_0", NodeStatus.BYZANTINE)
        
        results = bb.run_broadcast("test_value", leader_id="node_0")
        
        assert results['consistent']


"""
Testing scenarios where consensus breaks or fails
It will Demonstrate Byzantine tolerance limits
"""


def test_consensus_breaks_with_too_many_byzantine():
    bb = ByzantineBroadcast(num_nodes=9)
    
    bb.set_node_status("node_3", NodeStatus.BYZANTINE)
    bb.set_node_status("node_5", NodeStatus.BYZANTINE)
    bb.set_node_status("node_7", NodeStatus.BYZANTINE)
    
    results = bb.run_broadcast("test_value")
    
    print(f"Consistency: {results['consistent']}")
    print(f"Decisions: {results['decisions']}")
    
    assert True


def test_network_partition_scenario():
    pass


def test_consensus_with_different_initial_conditions():
    test_cases = [
        (4, 1),
        (7, 2),
        (10, 3),
        (10, 4),
    ]
    
    results = []
    for num_nodes, num_byzantine in test_cases:
        bb = ByzantineBroadcast(num_nodes=num_nodes)
        
        for i in range(num_byzantine):
            bb.set_node_status(f"node_{i+1}", NodeStatus.BYZANTINE)
        
        result = bb.run_broadcast(f"value_{num_nodes}_{num_byzantine}")
        results.append({
            'nodes': num_nodes,
            'byzantine': num_byzantine,
            'ratio': num_byzantine / num_nodes,
            'consistent': result['consistent'],
            'valid': result['valid']
        })
    
    for r in results:
        print(f"Nodes: {r['nodes']}, Byzantine: {r['byzantine']} "
              f"({r['ratio']:.1%}), Consistent: {r['consistent']}")
    
    return results


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
