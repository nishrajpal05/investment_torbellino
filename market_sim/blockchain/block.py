"""
Core Block Structure for Distributed Consensus Market Simulator
Implements immutable blocks containing market trades with cryptographic verification
"""

import hashlib
import json
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class Trade:
    """
    Represents a single market trade to be stored in the blockchain
    """
    trade_id: str
    timestamp: float
    symbol: str
    price: float
    quantity: float
    buyer_id: str
    seller_id: str
    trade_type: str  # 'market', 'limit', 'stop'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert trade to dictionary for hashing"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert trade to JSON string"""
        return json.dumps(self.to_dict(), sort_keys=True)
    
    def hash(self) -> str:
        """Generate cryptographic hash of the trade"""
        return hashlib.sha256(self.to_json().encode()).hexdigest()


@dataclass
class ValidatorSignature:
    """
    Signature from a validator who verified and approved this block
    In production, this would use actual digital signatures (Ed25519, ECDSA)
    For simulation, we use validator_id + block_hash
    """
    validator_id: str
    block_hash: str
    timestamp: float
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    def verify(self, block_hash: str) -> bool:
        """Verify signature matches the block hash"""
        return self.block_hash == block_hash


@dataclass
class Block:
    """
    Immutable block in the blockchain containing market trades
    
    Attributes:
        index: Block number in the chain
        timestamp: When block was created
        trades: List of trades in this block
        previous_hash: Hash of previous block (creates the chain)
        nonce: Proof of work nonce (for PoW consensus)
        validator_id: ID of validator who proposed this block
        signatures: List of validator signatures approving this block
        merkle_root: Root of merkle tree of all trades
    """
    index: int
    timestamp: float
    trades: List[Trade]
    previous_hash: str
    nonce: int = 0
    validator_id: str = ""
    signatures: List[ValidatorSignature] = field(default_factory=list)
    epoch: int = 0  # For Streamlet consensus
    notarized: bool = False  # For Streamlet consensus
    
    def __post_init__(self):
        """Calculate merkle root after initialization"""
        self._merkle_root = self._calculate_merkle_root()
        self._hash = None  # Cached hash
    
    def _calculate_merkle_root(self) -> str:
        """
        Calculate merkle root of all trades in the block
        Merkle trees allow efficient verification of trade inclusion
        """
        if not self.trades:
            return hashlib.sha256(b"empty").hexdigest()
        
        # Hash all trades
        trade_hashes = [trade.hash() for trade in self.trades]
        
        # Build merkle tree bottom-up
        while len(trade_hashes) > 1:
            if len(trade_hashes) % 2 == 1:
                # Duplicate last hash if odd number
                trade_hashes.append(trade_hashes[-1])
            
            # Hash pairs
            trade_hashes = [
                hashlib.sha256(
                    (trade_hashes[i] + trade_hashes[i + 1]).encode()
                ).hexdigest()
                for i in range(0, len(trade_hashes), 2)
            ]
        
        return trade_hashes[0]
    
    @property
    def merkle_root(self) -> str:
        """Get merkle root of trades"""
        return self._merkle_root
    
    def calculate_hash(self) -> str:
        """
        Calculate cryptographic hash of the block
        This hash uniquely identifies the block and includes:
        - All block metadata
        - Merkle root of trades (not individual trades - efficiency!)
        - Previous block hash (creates the chain)
        """
        if self._hash is not None:
            return self._hash
        
        block_data = {
            'index': self.index,
            'timestamp': self.timestamp,
            'merkle_root': self.merkle_root,
            'previous_hash': self.previous_hash,
            'nonce': self.nonce,
            'validator_id': self.validator_id,
            'epoch': self.epoch,
        }
        
        block_string = json.dumps(block_data, sort_keys=True)
        self._hash = hashlib.sha256(block_string.encode()).hexdigest()
        return self._hash
    
    def mine(self, difficulty: int = 4) -> None:
        """
        Proof of Work mining - find nonce that produces hash with leading zeros
        
        Args:
            difficulty: Number of leading zeros required in hash
        """
        target = '0' * difficulty
        self._hash = None  # Reset cached hash
        
        while not self.calculate_hash().startswith(target):
            self.nonce += 1
            self._hash = None  # Reset cache for each attempt
        
        print(f"Block mined! Nonce: {self.nonce}, Hash: {self.calculate_hash()}")
    
    def add_signature(self, validator_signature: ValidatorSignature) -> None:
        """
        Add a validator signature to this block
        Used in BFT consensus where multiple validators approve blocks
        """
        if validator_signature.verify(self.calculate_hash()):
            self.signatures.append(validator_signature)
        else:
            raise ValueError("Invalid signature for this block")
    
    def is_valid_proof(self, difficulty: int = 4) -> bool:
        """
        Verify that block's proof of work is valid
        """
        target = '0' * difficulty
        return self.calculate_hash().startswith(target)
    
    def has_quorum(self, total_validators: int, byzantine_tolerance: float = 0.33) -> bool:
        """
        Check if block has enough signatures to be considered valid
        Byzantine fault tolerance: need > 2/3 of validators
        
        Args:
            total_validators: Total number of validators in network
            byzantine_tolerance: Fraction of Byzantine validators to tolerate
        
        Returns:
            True if block has quorum of signatures
        """
        required_signatures = int(total_validators * (1 - byzantine_tolerance)) + 1
        return len(self.signatures) >= required_signatures
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary for serialization"""
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'trades': [trade.to_dict() for trade in self.trades],
            'previous_hash': self.previous_hash,
            'nonce': self.nonce,
            'validator_id': self.validator_id,
            'signatures': [sig.to_dict() for sig in self.signatures],
            'merkle_root': self.merkle_root,
            'hash': self.calculate_hash(),
            'epoch': self.epoch,
            'notarized': self.notarized,
        }
    
    def to_json(self) -> str:
        """Convert block to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Block':
        """Create block from dictionary"""
        trades = [Trade(**t) for t in data.get('trades', [])]
        signatures = [ValidatorSignature(**s) for s in data.get('signatures', [])]
        
        return cls(
            index=data['index'],
            timestamp=data['timestamp'],
            trades=trades,
            previous_hash=data['previous_hash'],
            nonce=data.get('nonce', 0),
            validator_id=data.get('validator_id', ''),
            signatures=signatures,
            epoch=data.get('epoch', 0),
            notarized=data.get('notarized', False),
        )
    
    @classmethod
    def create_genesis_block(cls) -> 'Block':
        """
        Create the first block in the blockchain (genesis block)
        Genesis block has no previous hash and no trades
        """
        return cls(
            index=0,
            timestamp=time.time(),
            trades=[],
            previous_hash="0" * 64,  # 64 zeros (SHA-256 length)
            validator_id="genesis",
        )
    
    def __repr__(self) -> str:
        return (f"Block(index={self.index}, "
                f"trades={len(self.trades)}, "
                f"hash={self.calculate_hash()[:16]}..., "
                f"signatures={len(self.signatures)})")


# Example usage
if __name__ == "__main__":
    # Create genesis block
    genesis = Block.create_genesis_block()
    print(f"Genesis Block: {genesis}")
    print(f"Genesis Hash: {genesis.calculate_hash()}")
    print()
    
    # Create a block with trades
    trades = [
        Trade(
            trade_id="trade_001",
            timestamp=time.time(),
            symbol="AAPL",
            price=150.50,
            quantity=100,
            buyer_id="buyer_123",
            seller_id="seller_456",
            trade_type="market"
        ),
        Trade(
            trade_id="trade_002",
            timestamp=time.time(),
            symbol="GOOGL",
            price=2800.75,
            quantity=50,
            buyer_id="buyer_789",
            seller_id="seller_012",
            trade_type="limit"
        ),
    ]
    
    block = Block(
        index=1,
        timestamp=time.time(),
        trades=trades,
        previous_hash=genesis.calculate_hash(),
        validator_id="validator_001"
    )
    
    print(f"Block 1: {block}")
    print(f"Merkle Root: {block.merkle_root}")
    print(f"Block Hash: {block.calculate_hash()}")
    print()
    
    # Mine the block (Proof of Work)
    print("Mining block...")
    block.mine(difficulty=4)
    print()
    
    # Add validator signatures (BFT consensus)
    sig1 = ValidatorSignature("validator_002", block.calculate_hash(), time.time())
    sig2 = ValidatorSignature("validator_003", block.calculate_hash(), time.time())
    
    block.add_signature(sig1)
    block.add_signature(sig2)
    
    print(f"Block has {len(block.signatures)} signatures")
    print(f"Has quorum (3 validators, 33% tolerance): {block.has_quorum(3)}")
    print()
    
    # Serialize block
    print("Block as JSON:")
    print(block.to_json())
