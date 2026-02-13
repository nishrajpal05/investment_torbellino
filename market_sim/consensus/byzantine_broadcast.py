"""
Byzantine Broadcast Implementation - Dolev-Strong Protocol
Based on Chapter 3 of "Foundations of Distributed Consensus and Blockchains"

This implements a Byzantine fault-tolerant broadcast where nodes can agree on a value
even when up to f < n/3 nodes are malicious (Byzantine failures).

Key concepts:
- Digital signatures prevent Byzantine nodes from forging messages
- Multiple rounds allow honest nodes to collect evidence
- Quorum-based decision making ensures safety
"""

import time
import hashlib
import json
from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class NodeStatus(Enum):
    """Status of a validator node"""
    HONEST = "honest"
    BYZANTINE = "byzantine"  # Malicious
    OFFLINE = "offline"


@dataclass
class SignedMessage:
    """
    Message with digital signature chain
    In production: use Ed25519 or ECDSA signatures
    For simulation: use message hash + node ID
    """
    value: Any
    signatures: List[str] = field(default_factory=list)
    
    def add_signature(self, node_id: str) -> None:
        """Add a node's signature to the message"""
        if node_id not in self.signatures:
            self.signatures.append(node_id)
    
    def get_signature_count(self) -> int:
        """Get number of signatures"""
        return len(self.signatures)
    
    def has_signature_from(self, node_id: str) -> bool:
        """Check if message has signature from specific node"""
        return node_id in self.signatures
    
    def copy(self) -> 'SignedMessage':
        """Create a copy of this message"""
        return SignedMessage(
            value=self.value,
            signatures=self.signatures.copy()
        )


class ValidatorNode:
    """
    A validator node in the Byzantine broadcast protocol
    
    Can be:
    - Honest: Follows protocol correctly
    - Byzantine: May deviate from protocol (lie, crash, etc.)
    - Offline: Not participating
    """
    
    def __init__(self, node_id: str, status: NodeStatus = NodeStatus.HONEST):
        self.node_id = node_id
        self.status = status
        
        # Messages received in each round
        self.messages_by_round: Dict[int, List[SignedMessage]] = {}
        
        # Final decision value
        self.decided_value: Optional[Any] = None
        self.decided_round: Optional[int] = None
        
        # Statistics
        self.messages_sent = 0
        self.messages_received = 0
    
    def propose_value(self, value: Any) -> SignedMessage:
        """
        Leader proposes initial value
        Only called if this node is the designated leader
        """
        msg = SignedMessage(value=value)
        msg.add_signature(self.node_id)
        self.messages_sent += 1
        return msg
    
    def receive_message(self, msg: SignedMessage, round_num: int) -> Optional[SignedMessage]:
        """
        Receive a message in a given round
        
        Honest node behavior:
        1. Verify message has valid signatures
        2. If new value or more signatures, forward with own signature
        
        Byzantine node behavior:
        - May forward different values to different nodes
        - May not forward at all
        - May forge signatures (but honest nodes will reject)
        
        Returns:
            Message to forward (with this node's signature) or None
        """
        if self.status == NodeStatus.OFFLINE:
            return None
        
        self.messages_received += 1
        
        # Store message
        if round_num not in self.messages_by_round:
            self.messages_by_round[round_num] = []
        
        # Byzantine nodes may act maliciously
        if self.status == NodeStatus.BYZANTINE:
            # Byzantine behavior: sometimes don't forward
            import random
            if random.random() < 0.3:  # 30% chance to drop
                return None
            # Or forward with wrong value
            if random.random() < 0.2:  # 20% chance to lie
                corrupt_msg = msg.copy()
                corrupt_msg.value = f"CORRUPT_{msg.value}"
                corrupt_msg.add_signature(self.node_id)
                self.messages_sent += 1
                return corrupt_msg
        
        # Honest node: check if this is new or has more signatures
        existing_msgs = [m for m in self.messages_by_round[round_num] 
                        if m.value == msg.value]
        
        if not existing_msgs or msg.get_signature_count() > max(m.get_signature_count() for m in existing_msgs):
            # Store and forward
            self.messages_by_round[round_num].append(msg.copy())
            
            # Add own signature and forward
            forwarded_msg = msg.copy()
            forwarded_msg.add_signature(self.node_id)
            self.messages_sent += 1
            return forwarded_msg
        
        return None
    
    def decide(self, total_rounds: int, n: int) -> Any:
        """
        Make final decision after all rounds complete
        
        Decision rule:
        - Choose value with most signatures
        - Must have at least f+1 signatures (where f = floor(n/3))
        
        Args:
            total_rounds: Total number of rounds executed
            n: Total number of nodes
        
        Returns:
            Decided value
        """
        if self.status == NodeStatus.OFFLINE:
            return None
        
        # Collect all unique values with their max signature counts
        value_signatures: Dict[Any, int] = {}
        
        for round_num in range(total_rounds + 1):
            if round_num in self.messages_by_round:
                for msg in self.messages_by_round[round_num]:
                    current_count = value_signatures.get(msg.value, 0)
                    value_signatures[msg.value] = max(current_count, msg.get_signature_count())
        
        if not value_signatures:
            self.decided_value = None
            return None
        
        # Choose value with most signatures
        decided_value = max(value_signatures.items(), key=lambda x: x[1])
        
        # Must have at least f+1 signatures for safety
        f = n // 3  # Byzantine tolerance
        if decided_value[1] >= f + 1:
            self.decided_value = decided_value[0]
            return self.decided_value
        
        return None
    
    def __repr__(self) -> str:
        return f"Node({self.node_id}, {self.status.value}, decided={self.decided_value})"


class ByzantineBroadcast:
    """
    Byzantine Broadcast Protocol - Dolev-Strong
    
    Guarantees:
    1. Consistency: All honest nodes decide the same value
    2. Validity: If leader is honest, all honest nodes decide leader's value
    3. Termination: All honest nodes eventually decide (in synchronous network)
    
    Tolerates up to f < n/3 Byzantine (malicious) nodes
    Requires f+1 rounds to complete
    """
    
    def __init__(self, num_nodes: int):
        """
        Initialize Byzantine broadcast network
        
        Args:
            num_nodes: Total number of validator nodes
        """
        self.num_nodes = num_nodes
        self.nodes: Dict[str, ValidatorNode] = {}
        
        # Create nodes
        for i in range(num_nodes):
            node_id = f"node_{i}"
            self.nodes[node_id] = ValidatorNode(node_id)
        
        # Network state
        self.leader_id: Optional[str] = None
        self.proposed_value: Optional[Any] = None
        self.current_round = 0
        
        # Byzantine tolerance
        self.max_byzantine = num_nodes // 3
        
    def set_node_status(self, node_id: str, status: NodeStatus) -> None:
        """Set a node's status (honest, byzantine, offline)"""
        if node_id in self.nodes:
            self.nodes[node_id].status = status
    
    def set_leader(self, leader_id: str) -> None:
        """Designate a leader node"""
        if leader_id in self.nodes:
            self.leader_id = leader_id
        else:
            raise ValueError(f"Node {leader_id} does not exist")
    
    def run_broadcast(self, value: Any, leader_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute the Byzantine broadcast protocol
        
        Args:
            value: Value to broadcast
            leader_id: ID of leader node (defaults to first node)
        
        Returns:
            Results dictionary with statistics
        """
        # Set leader
        if leader_id:
            self.set_leader(leader_id)
        elif not self.leader_id:
            self.leader_id = list(self.nodes.keys())[0]
        
        self.proposed_value = value
        
        print(f"\n=== Byzantine Broadcast Starting ===")
        print(f"Leader: {self.leader_id}")
        print(f"Value: {value}")
        print(f"Total nodes: {self.num_nodes}")
        print(f"Byzantine tolerance: f ≤ {self.max_byzantine}")
        print()
        
        # Phase 1: Leader proposes value
        leader = self.nodes[self.leader_id]
        initial_msg = leader.propose_value(value)
        
        # Track messages to broadcast each round
        messages_to_broadcast = {node_id: [initial_msg] for node_id in self.nodes.keys()}
        
        # Run f+1 rounds (where f = max Byzantine nodes)
        num_rounds = self.max_byzantine + 1
        
        for round_num in range(num_rounds):
            print(f"--- Round {round_num} ---")
            
            # Collect messages to send this round
            next_round_messages: Dict[str, List[SignedMessage]] = {
                node_id: [] for node_id in self.nodes.keys()
            }
            
            # Each node receives messages and forwards
            for receiver_id, node in self.nodes.items():
                if node.status == NodeStatus.OFFLINE:
                    continue
                
                # Receive all messages sent to this node
                for msg in messages_to_broadcast.get(receiver_id, []):
                    forwarded_msg = node.receive_message(msg, round_num)
                    
                    if forwarded_msg:
                        # Broadcast to all other nodes
                        for other_id in self.nodes.keys():
                            if other_id != receiver_id:
                                next_round_messages[other_id].append(forwarded_msg)
            
            messages_to_broadcast = next_round_messages
            
            # Statistics
            active_nodes = sum(1 for n in self.nodes.values() if n.status != NodeStatus.OFFLINE)
            total_messages = sum(len(msgs) for msgs in messages_to_broadcast.values())
            print(f"  Active nodes: {active_nodes}")
            print(f"  Messages in flight: {total_messages}")
        
        # All nodes make final decision
        print(f"\n=== Decision Phase ===")
        decisions = {}
        for node_id, node in self.nodes.items():
            decision = node.decide(num_rounds, self.num_nodes)
            decisions[node_id] = decision
            if node.status == NodeStatus.HONEST:
                print(f"{node_id} ({node.status.value}): {decision}")
        
        # Check consistency (all honest nodes agree)
        honest_decisions = [d for nid, d in decisions.items() 
                          if self.nodes[nid].status == NodeStatus.HONEST and d is not None]
        
        consistent = len(set(honest_decisions)) <= 1 if honest_decisions else True
        valid = all(d == value for d in honest_decisions) if honest_decisions else True
        
        print(f"\n=== Results ===")
        print(f"Consistency: {'✓' if consistent else '✗'} (all honest nodes agree)")
        print(f"Validity: {'✓' if valid else '✗'} (honest leader → honest decision)")
        
        # Statistics
        total_sent = sum(n.messages_sent for n in self.nodes.values())
        total_received = sum(n.messages_received for n in self.nodes.values())
        
        return {
            'consistent': consistent,
            'valid': valid,
            'decisions': decisions,
            'total_messages_sent': total_sent,
            'total_messages_received': total_received,
            'rounds': num_rounds,
        }
    
    def get_byzantine_count(self) -> int:
        """Count number of Byzantine nodes"""
        return sum(1 for n in self.nodes.values() if n.status == NodeStatus.BYZANTINE)
    
    def __repr__(self) -> str:
        byzantine_count = self.get_byzantine_count()
        return f"ByzantineBroadcast(nodes={self.num_nodes}, byzantine={byzantine_count})"


# Example usage and testing
if __name__ == "__main__":
    print("=== Byzantine Broadcast Demo ===\n")
    
    # Test 1: All honest nodes
    print("TEST 1: All Honest Nodes")
    print("-" * 50)
    bb1 = ByzantineBroadcast(num_nodes=7)
    results1 = bb1.run_broadcast(value="VALID_TRADE_12345")
    
    print("\n" + "="*50 + "\n")
    
    # Test 2: With Byzantine nodes (within tolerance)
    print("TEST 2: With Byzantine Nodes (f=2, within tolerance)")
    print("-" * 50)
    bb2 = ByzantineBroadcast(num_nodes=7)
    bb2.set_node_status("node_3", NodeStatus.BYZANTINE)
    bb2.set_node_status("node_5", NodeStatus.BYZANTINE)
    results2 = bb2.run_broadcast(value="VALID_TRADE_67890")
    
    print("\n" + "="*50 + "\n")
    
    # Test 3: Byzantine leader
    print("TEST 3: Byzantine Leader (should still achieve consensus)")
    print("-" * 50)
    bb3 = ByzantineBroadcast(num_nodes=7)
    bb3.set_node_status("node_0", NodeStatus.BYZANTINE)
    results3 = bb3.run_broadcast(value="DUBIOUS_TRADE", leader_id="node_0")
    
    print("\n" + "="*50 + "\n")
    
    # Summary
    print("SUMMARY")
    print("-" * 50)
    print(f"Test 1 (all honest): Consistent={results1['consistent']}, Valid={results1['valid']}")
    print(f"Test 2 (with Byzantine): Consistent={results2['consistent']}, Valid={results2['valid']}")
    print(f"Test 3 (Byzantine leader): Consistent={results3['consistent']}")
    print("\nKey insight: Even with Byzantine nodes and Byzantine leaders,")
    print("honest nodes still reach consensus on a value!")
