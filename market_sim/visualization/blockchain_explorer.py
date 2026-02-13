"""
Simple blockchain visualization
Creates HTML report of blockchain state
"""

from typing import List
from ..blockchain.chain import Blockchain
from ..blockchain.block import Block
import json


class BlockchainExplorer:
    """
    Generate HTML visualization of blockchain
    """
    
    def __init__(self, blockchain: Blockchain):
        self.blockchain = blockchain
    
    def generate_html(self, output_file: str = "blockchain_explorer.html"):
        """
        Generate interactive HTML explorer
        """
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Blockchain Explorer</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    background: #f5f5f5;
                }}
                .block {{
                    background: white;
                    border: 2px solid #333;
                    border-radius: 8px;
                    padding: 15px;
                    margin: 10px 0;
                }}
                .block-header {{
                    font-weight: bold;
                    color: #2196F3;
                    margin-bottom: 10px;
                }}
                .trade {{
                    background: #e3f2fd;
                    padding: 8px;
                    margin: 5px 0;
                    border-radius: 4px;
                }}
                .stats {{
                    background: #fff3e0;
                    padding: 15px;
                    border-radius: 8px;
                    margin-bottom: 20px;
                }}
            </style>
        </head>
        <body>
            <h1>🔗 Blockchain Explorer</h1>
            
            <div class="stats">
                <h2>Statistics</h2>
                <p><strong>Total Blocks:</strong> {len(self.blockchain.chain)}</p>
                <p><strong>Total Trades:</strong> {self.blockchain.total_trades}</p>
                <p><strong>Total Volume:</strong> ${self.blockchain.total_volume:,.2f}</p>
                <p><strong>Chain Valid:</strong> {'✓ Yes' if self.blockchain.is_chain_valid() else '✗ No'}</p>
            </div>
            
            <h2>Blocks</h2>
        """
        
        for block in reversed(self.blockchain.chain):
            html += self._render_block(block)
        
        html += """
        </body>
        </html>
        """
        
        with open(output_file, 'w') as f:
            f.write(html)
        
        print(f"Explorer generated: {output_file}")
    
    def _render_block(self, block: Block) -> str:
        """Render a single block"""
        trade_html = ""
        for trade in block.trades:
            trade_html += f"""
                <div class="trade">
                    {trade.symbol}: {trade.quantity} @ ${trade.price}
                    ({trade.buyer_id} ← {trade.seller_id})
                </div>
            """
        
        return f"""
            <div class="block">
                <div class="block-header">
                    Block #{block.index} | {len(block.trades)} trades
                </div>
                <p><strong>Hash:</strong> <code>{block.calculate_hash()[:32]}...</code></p>
                <p><strong>Previous:</strong> <code>{block.previous_hash[:32]}...</code></p>
                <p><strong>Merkle Root:</strong> <code>{block.merkle_root[:32]}...</code></p>
                <p><strong>Validator:</strong> {block.validator_id}</p>
                <p><strong>Signatures:</strong> {len(block.signatures)}</p>
                
                {trade_html if trade_html else "<p><em>No trades (genesis block)</em></p>"}
            </div>
        """


# Example usage
if __name__ == "__main__":
    from ..blockchain.chain import Blockchain
    from ..blockchain.block import Trade
    import time
    
    # Create sample blockchain
    bc = Blockchain(difficulty=2)
    
    for i in range(3):
        trade = Trade(
            f"trade_{i}",
            time.time(),
            "AAPL",
            150.0 + i,
            100,
            f"buyer_{i}",
            f"seller_{i}",
            "market"
        )
        bc.add_trade(trade)
        block = bc.create_block(f"miner_{i}")
        bc.add_block(block, mine=True)
    
    # Generate explorer
    explorer = BlockchainExplorer(bc)
    explorer.generate_html()