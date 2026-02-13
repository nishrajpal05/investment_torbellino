"""
Price Oracle with Byzantine Fault Tolerance
Aggregates price data from multiple sources using consensus
"""

from typing import List, Dict, Optional
from ..blockchain.block import Trade
from .byzantine_broadcast import ByzantineBroadcast
import statistics

class PriceOracle:
    """
    Byzantine-tolerant price aggregation
    
    Problem: Multiple exchanges report different prices for same asset
    Solution: Use BFT consensus to agree on single price
    """
    
    def __init__(self, num_validators: int):
        self.broadcast = ByzantineBroadcast(num_validators)
        self.price_history: Dict[str, List[float]] = {}
    
    def aggregate_price(self, symbol: str, 
                       price_feeds: Dict[str, float]) -> Optional[float]:
        """
        Get consensus price from multiple feeds
        
        Args:
            symbol: Trading symbol (e.g., 'AAPL')
            price_feeds: Dict of {source_id: price}
        
        Returns:
            Consensus price or None if no consensus
        """
        # Use Byzantine broadcast to agree on median price
        prices = list(price_feeds.values())
        median_price = statistics.median(prices)
        
        # Run consensus on the median
        result = self.broadcast.run_broadcast(median_price)
        
        if result['consistent']:
            # Store in history
            if symbol not in self.price_history:
                self.price_history[symbol] = []
            self.price_history[symbol].append(median_price)
            
            return median_price
        
        return None
    
    def detect_outliers(self, price_feeds: Dict[str, float],
                       threshold: float = 2.0) -> List[str]:
        """
        Detect potentially Byzantine price feeds
        
        Args:
            price_feeds: Dict of {source_id: price}
            threshold: Z-score threshold for outlier detection
        
        Returns:
            List of suspicious source IDs
        """
        prices = list(price_feeds.values())
        mean_price = statistics.mean(prices)
        std_price = statistics.stdev(prices) if len(prices) > 1 else 0
        
        outliers = []
        for source_id, price in price_feeds.items():
            if std_price > 0:
                z_score = abs(price - mean_price) / std_price
                if z_score > threshold:
                    outliers.append(source_id)
        
        return outliers