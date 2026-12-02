import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import networkx as nx


class ConsensusVisualizer:
    
    def __init__(self, num_nodes: int):
        self.num_nodes = num_nodes
        self.fig, (self.ax1, self.ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Network graph
        self.G = nx.complete_graph(num_nodes)
        self.pos = nx.spring_layout(self.G)
        
    def update(self, frame, consensus_state):
        self.ax1.clear()
        self.ax2.clear()
        
        # Draw network with current messages
        node_colors = [
            'red' if node.status == 'byzantine' else 'green'
            for node in consensus_state.nodes
        ]
        
        nx.draw(self.G, self.pos, node_color=node_colors, 
                with_labels=True, ax=self.ax1)
        
        # Draw message count per round
        rounds = list(range(len(consensus_state.message_counts)))
        counts = consensus_state.message_counts
        self.ax2.bar(rounds, counts)
        self.ax2.set_xlabel('Round')
        self.ax2.set_ylabel('Messages')
        
    def show_live(self, consensus_run):
        ani = FuncAnimation(
            self.fig, 
            self.update, 
            frames=range(100),
            fargs=(consensus_run,),
            interval=100
        )
        plt.show()