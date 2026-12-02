## 1 Introduction
Graph neural networks face a scalability challenge on large graphs [1]. This problem is important because real-world graphs contain millions of nodes, and message passing on such graphs exceeds memory limits. Existing aggregation methods trade accuracy for scale, leaving an open constraint for subgraph sampling.

## 2 Related Work
Existing methods can be grouped by their aggregation strategy. GCN aggregates neighbors uniformly and is limited to small graphs [2]. GAT uses learned attention and outperforms GCN on Cora, but its memory cost grows with attention over neighborhoods [3]. Both methods share a limitation: they cannot scale to graphs beyond 10^5 nodes [2,3].

## 3 Research Gap
Although GCN and GAT improve node classification, neither supports large-scale graphs beyond 10^5 nodes [2,3]. To the best of our knowledge, no method addresses this gap with provable memory bounds.

## 4 Contributions
- We propose a scalable graph method with bounded memory (Figure 3).
- We show it outperforms GCN by 5% on large graphs (Table 2).
