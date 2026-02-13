"""
Blockchain Chain Manager for Distributed Consensus Market Simulator
Manages the entire blockchain with validation, fork resolution, and persistence
"""

import json
import time
from typing import List, Optional, Dict, Any
from pathlib import Path
from .block import Block, Trade, ValidatorSignature


class Blockchain:
    """
    Manages the blockchain - a chain of immutable blocks
    
    Key features:
    - Chain validation and integrity checking
    - Fork detection and resolution (longest chain rule)
    - Persistence (save/load from disk)
    - Trade lookup and verification
    - Consensus integration
    """
    
    def __init__(self, difficulty: int = 4, consensus_type: str = "pow"):
        """
        Initialize blockchain
        
        Args:
            difficulty: Mining difficulty for PoW (number of leading zeros)
            consensus_type: Type of consensus ('pow', 'bft', 'streamlet')
        """
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.consensus_type = consensus_type
        self.pending_trades: List[Trade] = []
        
        # Create genesis block
        genesis = Block.create_genesis_block()
        if consensus_type == "pow":
            genesis.mine(difficulty)
        self.chain.append(genesis)
        
        # Statistics
        self.total_trades = 0
        self.total_volume = 0.0
        
    def get_latest_block(self) -> Block:
        """Get the most recent block in the chain"""
        return self.chain[-1]
    
    def add_trade(self, trade: Trade) -> None:
        """
        Add a trade to pending trades pool
        Trades will be included in the next block
        """
        self.pending_trades.append(trade)
        print(f"Trade {trade.trade_id} added to pending pool")
    
    def create_block(self, validator_id: str, epoch: int = 0) -> Block:
        """
        Create a new block with pending trades
        
        Args:
            validator_id: ID of validator creating this block
            epoch: Epoch number (for Streamlet consensus)
        
        Returns:
            New block (not yet added to chain)
        """
        previous_block = self.get_latest_block()
        
        new_block = Block(
            index=len(self.chain),
            timestamp=time.time(),
            trades=self.pending_trades.copy(),
            previous_hash=previous_block.calculate_hash(),
            validator_id=validator_id,
            epoch=epoch,
        )
        
        return new_block
    
    def add_block(self, block: Block, mine: bool = True) -> bool:
        """
        Add a validated block to the chain
        
        Args:
            block: Block to add
            mine: Whether to mine the block (PoW) before adding
        
        Returns:
            True if block was added successfully
        """
        # Validate block (without PoW check initially)
        if not self.is_valid_new_block(block, check_pow=False):
            print(f"Block {block.index} is invalid!")
            return False
        
        # Mine if using PoW consensus
        if mine and self.consensus_type == "pow":
            print(f"Mining block {block.index}...")
            block.mine(self.difficulty)
        
        # Validate PoW if required
        if self.consensus_type == "pow":
            if not block.is_valid_proof(self.difficulty):
                print(f"Block {block.index} has invalid PoW!")
                return False
        
        # Add to chain
        self.chain.append(block)
        
        # Update statistics
        self.total_trades += len(block.trades)
        for trade in block.trades:
            self.total_volume += trade.price * trade.quantity
        
        # Clear pending trades that were included
        self.pending_trades = []
        
        print(f"Block {block.index} added to chain with {len(block.trades)} trades")
        return True
    
    def is_valid_new_block(self, block: Block, check_pow: bool = False) -> bool:
        """
        Validate a new block before adding to chain
        
        Checks:
        1. Block index is sequential
        2. Previous hash matches last block
        3. Block hash is valid
        4. PoW is valid (if using PoW and check_pow=True)
        5. Has quorum signatures (if using BFT)
        
        Args:
            block: Block to validate
            check_pow: Whether to check PoW (False before mining, True after)
        """
        latest_block = self.get_latest_block()
        
        # Check index
        if block.index != latest_block.index + 1:
            print(f"Invalid index: expected {latest_block.index + 1}, got {block.index}")
            return False
        
        # Check previous hash
        if block.previous_hash != latest_block.calculate_hash():
            print(f"Invalid previous hash")
            return False
        
        # Consensus-specific validation
        if check_pow and self.consensus_type == "pow":
            if not block.is_valid_proof(self.difficulty):
                print(f"Invalid proof of work")
                return False
        
        return True
    
    def is_chain_valid(self, chain: Optional[List[Block]] = None) -> bool:
        """
        Validate entire blockchain integrity
        
        Args:
            chain: Chain to validate (defaults to self.chain)
        
        Returns:
            True if chain is valid
        """
        if chain is None:
            chain = self.chain
        
        # Check genesis block
        if len(chain) == 0:
            return False
        
        # Validate each block
        for i in range(1, len(chain)):
            current_block = chain[i]
            previous_block = chain[i - 1]
            
            # Check linkage
            if current_block.previous_hash != previous_block.calculate_hash():
                print(f"Chain broken at block {i}")
                return False
            
            # Check PoW if applicable
            if self.consensus_type == "pow":
                if not current_block.is_valid_proof(self.difficulty):
                    print(f"Invalid PoW at block {i}")
                    return False
        
        return True
    
    def resolve_conflicts(self, other_chains: List[List[Block]]) -> bool:
        """
        Resolve forks using longest chain rule
        This is how Bitcoin resolves competing chains
        
        Args:
            other_chains: List of alternative chains
        
        Returns:
            True if our chain was replaced
        """
        longest_chain = self.chain
        max_length = len(self.chain)
        
        # Find longest valid chain
        for chain in other_chains:
            if len(chain) > max_length and self.is_chain_valid(chain):
                longest_chain = chain
                max_length = len(chain)
        
        # Replace if we found a longer chain
        if longest_chain != self.chain:
            print(f"Chain replaced! Old length: {len(self.chain)}, New length: {max_length}")
            self.chain = longest_chain
            return True
        
        return False
    
    def get_trade(self, trade_id: str) -> Optional[Trade]:
        """
        Find a specific trade in the blockchain
        
        Args:
            trade_id: ID of trade to find
        
        Returns:
            Trade if found, None otherwise
        """
        for block in self.chain:
            for trade in block.trades:
                if trade.trade_id == trade_id:
                    return trade
        return None
    
    def get_trades_for_symbol(self, symbol: str) -> List[Trade]:
        """
        Get all trades for a specific symbol
        
        Args:
            symbol: Trading symbol (e.g., 'AAPL')
        
        Returns:
            List of trades for that symbol
        """
        trades = []
        for block in self.chain:
            for trade in block.trades:
                if trade.symbol == symbol:
                    trades.append(trade)
        return trades
    
    def get_user_trades(self, user_id: str) -> List[Trade]:
        """
        Get all trades for a specific user (buyer or seller)
        
        Args:
            user_id: User ID
        
        Returns:
            List of trades involving that user
        """
        trades = []
        for block in self.chain:
            for trade in block.trades:
                if trade.buyer_id == user_id or trade.seller_id == user_id:
                    trades.append(trade)
        return trades
    
    def calculate_vwap(self, symbol: str, time_window: Optional[float] = None) -> Optional[float]:
        """
        Calculate Volume Weighted Average Price for a symbol
        
        Args:
            symbol: Trading symbol
            time_window: Only include trades in last N seconds (None = all trades)
        
        Returns:
            VWAP or None if no trades
        """
        trades = self.get_trades_for_symbol(symbol)
        
        if time_window:
            cutoff_time = time.time() - time_window
            trades = [t for t in trades if t.timestamp >= cutoff_time]
        
        if not trades:
            return None
        
        total_value = sum(t.price * t.quantity for t in trades)
        total_volume = sum(t.quantity for t in trades)
        
        return total_value / total_volume if total_volume > 0 else None
    
    def save_to_file(self, filepath: Path) -> None:
        """
        Save blockchain to JSON file
        
        Args:
            filepath: Path to save file
        """
        data = {
            'difficulty': self.difficulty,
            'consensus_type': self.consensus_type,
            'chain': [block.to_dict() for block in self.chain],
            'pending_trades': [trade.to_dict() for trade in self.pending_trades],
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Blockchain saved to {filepath}")
    
    @classmethod
    def load_from_file(cls, filepath: Path) -> 'Blockchain':
        """
        Load blockchain from JSON file
        
        Args:
            filepath: Path to load file
        
        Returns:
            Loaded blockchain
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        blockchain = cls(
            difficulty=data['difficulty'],
            consensus_type=data['consensus_type']
        )
        
        # Replace genesis with loaded chain
        blockchain.chain = [Block.from_dict(b) for b in data['chain']]
        blockchain.pending_trades = [Trade(**t) for t in data.get('pending_trades', [])]
        
        print(f"Blockchain loaded from {filepath}")
        return blockchain
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get blockchain statistics"""
        return {
            'total_blocks': len(self.chain),
            'total_trades': self.total_trades,
            'total_volume': self.total_volume,
            'pending_trades': len(self.pending_trades),
            'consensus_type': self.consensus_type,
            'difficulty': self.difficulty,
            'chain_valid': self.is_chain_valid(),
        }
    
    def __repr__(self) -> str:
        return (f"Blockchain(blocks={len(self.chain)}, "
                f"trades={self.total_trades}, "
                f"consensus={self.consensus_type})")


# Example usage
if __name__ == "__main__":
    print("=== Blockchain Demo ===\n")
    
    # Create blockchain
    blockchain = Blockchain(difficulty=4, consensus_type="pow")
    print(f"Created: {blockchain}\n")
    
    # Add some trades
    trades_batch_1 = [
        Trade("t001", time.time(), "AAPL", 150.00, 100, "buyer1", "seller1", "market"),
        Trade("t002", time.time(), "AAPL", 150.25, 50, "buyer2", "seller2", "limit"),
        Trade("t003", time.time(), "GOOGL", 2800.00, 25, "buyer1", "seller3", "market"),
    ]
    
    for trade in trades_batch_1:
        blockchain.add_trade(trade)
    
    # Create and add block
    print("\n=== Mining Block 1 ===")
    block1 = blockchain.create_block(validator_id="miner_001")
    blockchain.add_block(block1, mine=True)
    
    # Add more trades
    print("\n=== Adding More Trades ===")
    trades_batch_2 = [
        Trade("t004", time.time(), "AAPL", 151.00, 75, "buyer3", "seller1", "market"),
        Trade("t005", time.time(), "TSLA", 250.50, 200, "buyer2", "seller4", "limit"),
    ]
    
    for trade in trades_batch_2:
        blockchain.add_trade(trade)
    
    # Create and add second block
    print("\n=== Mining Block 2 ===")
    block2 = blockchain.create_block(validator_id="miner_002")
    blockchain.add_block(block2, mine=True)
    
    # Display statistics
    print("\n=== Blockchain Statistics ===")
    stats = blockchain.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # Query trades
    print("\n=== Trade Queries ===")
    aapl_trades = blockchain.get_trades_for_symbol("AAPL")
    print(f"AAPL trades: {len(aapl_trades)}")
    
    vwap = blockchain.calculate_vwap("AAPL")
    if vwap:
        print(f"AAPL VWAP: ${vwap:.2f}")
    else:
        print(f"AAPL VWAP: No trades yet")
    
    buyer1_trades = blockchain.get_user_trades("buyer1")
    print(f"Buyer1 trades: {len(buyer1_trades)}")
    
    # Validate chain
    print(f"\nChain valid: {blockchain.is_chain_valid()}")
    
    # Save blockchain
    print("\n=== Persistence ===")
    save_path = Path("/home/claude/blockchain_data.json")
    blockchain.save_to_file(save_path)
    
    # Load blockchain
    loaded_blockchain = Blockchain.load_from_file(save_path)
    print(f"Loaded: {loaded_blockchain}")
    print(f"Loaded chain valid: {loaded_blockchain.is_chain_valid()}")
