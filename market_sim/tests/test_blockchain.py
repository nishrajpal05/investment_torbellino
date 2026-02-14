"""
Comprehensive blockchain tests
"""

import sys
import time
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from blockchain.block import Block, Trade, ValidatorSignature
from blockchain.chain import Blockchain


class TestBlock:
    """Test Block functionality"""
    
    def test_genesis_block(self):
        """Test genesis block creation"""
        genesis = Block.create_genesis_block()
        assert genesis.index == 0
        assert genesis.previous_hash == "0" * 64
        assert len(genesis.trades) == 0
    
    def test_block_with_trades(self):
        """Test block with trades"""
        trades = [
            Trade("t1", time.time(), "AAPL", 150.0, 100, "b1", "s1", "market")
        ]
        block = Block(
            index=1,
            timestamp=time.time(),
            trades=trades,
            previous_hash="genesis_hash"
        )
        
        assert len(block.trades) == 1
        assert block.merkle_root is not None
    
    def test_block_hashing(self):
        """Test block hash is deterministic"""
        block = Block.create_genesis_block()
        hash1 = block.calculate_hash()
        hash2 = block.calculate_hash()
        assert hash1 == hash2
    
    def test_proof_of_work(self):
        """Test PoW mining"""
        block = Block.create_genesis_block()
        block.mine(difficulty=2)  # Easy difficulty for testing
        assert block.calculate_hash().startswith("00")
    
    def test_validator_signatures(self):
        """Test BFT signatures"""
        block = Block.create_genesis_block()
        
        sig1 = ValidatorSignature("val1", block.calculate_hash(), time.time())
        sig2 = ValidatorSignature("val2", block.calculate_hash(), time.time())
        
        block.add_signature(sig1)
        block.add_signature(sig2)
        
        assert len(block.signatures) == 2
        assert block.has_quorum(2, 0.33) 


class TestBlockchain:
    """Test Blockchain functionality"""
    
    def test_blockchain_creation(self):
        """Test blockchain initialization"""
        bc = Blockchain()
        assert len(bc.chain) == 1  # Genesis block
        assert bc.is_chain_valid()
    
    def test_add_trade(self):
        """Test adding trades"""
        bc = Blockchain()
        trade = Trade("t1", time.time(), "AAPL", 150.0, 100, "b1", "s1", "market")
        bc.add_trade(trade)
        assert len(bc.pending_trades) == 1
    
    def test_create_and_add_block(self):
        """Test block creation and addition"""
        bc = Blockchain(difficulty=2)  # Easy difficulty
        
        # Add trade
        trade = Trade("t1", time.time(), "AAPL", 150.0, 100, "b1", "s1", "market")
        bc.add_trade(trade)
        
        # Create block
        block = bc.create_block("miner1")
        bc.add_block(block, mine=True)
        
        assert len(bc.chain) == 2
        assert bc.total_trades == 1
        assert bc.is_chain_valid()
    
    def test_invalid_block_rejected(self):
        """Test invalid blocks are rejected"""
        bc = Blockchain()
        
        # Create block with wrong previous hash
        bad_block = Block(
            index=1,
            timestamp=time.time(),
            trades=[],
            previous_hash="wrong_hash"
        )
        
        result = bc.add_block(bad_block)
        assert result == False
        assert len(bc.chain) == 1  # Still just genesis
    
    def test_trade_queries(self):
        """Test trade query functionality"""
        bc = Blockchain(difficulty=2)
        
        # Add multiple trades
        trades = [
            Trade("t1", time.time(), "AAPL", 150.0, 100, "b1", "s1", "market"),
            Trade("t2", time.time(), "AAPL", 151.0, 50, "b2", "s2", "limit"),
            Trade("t3", time.time(), "GOOGL", 2800.0, 25, "b1", "s3", "market"),
        ]
        
        for trade in trades:
            bc.add_trade(trade)
        
        block = bc.create_block("miner1")
        bc.add_block(block, mine=True)
        
        # Query by symbol
        aapl_trades = bc.get_trades_for_symbol("AAPL")
        assert len(aapl_trades) == 2
        
        # Query by user
        b1_trades = bc.get_user_trades("b1")
        assert len(b1_trades) == 2
        
        # Calculate VWAP
        vwap = bc.calculate_vwap("AAPL")
        assert vwap is not None
        assert 150.0 <= vwap <= 151.0
    
    def test_chain_persistence(self, tmp_path):
        """Test save and load"""
        bc = Blockchain(difficulty=2)
        
        trade = Trade("t1", time.time(), "AAPL", 150.0, 100, "b1", "s1", "market")
        bc.add_trade(trade)
        block = bc.create_block("miner1")
        bc.add_block(block, mine=True)
        
        # Save
        filepath = tmp_path / "test_chain.json"
        bc.save_to_file(filepath)
        
        # Load
        loaded_bc = Blockchain.load_from_file(filepath)
        assert len(loaded_bc.chain) == len(bc.chain)
        assert loaded_bc.is_chain_valid()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])