# 材料 digest（相关工作 / 分组比较 / gap 依据）

- case_id: demo-intro-001
- material_status: ok

## 相关工作（结论 / 适用条件 / 局限 / 来源）

| ref_id | work | conclusion | conditions | limitation | source |
|-|-|-|-|-|-|
| [1] | Wu et al. (2019, survey) | GNNs face a scalability challenge on large graphs | comprehensive survey | identifies scalability as an open problem | materials.md#L4 |
| [2] | GCN (Kipf & Welling, 2017) | aggregates neighbors uniformly (localized spectral convolution) | transductive; small graphs | full-graph computation; cannot scale beyond 10^5 nodes | materials.md#L7 |
| [3] | GAT (Veličković et al., 2018) | learned attention weights over neighborhoods | inductive | memory cost grows with attention over neighborhoods | materials.md#L10 |

## 分组比较表

| work | aggregation strategy | scalability | setting |
|-|-|-|-|
| GCN [2] | uniform | small (≤10^5 nodes) | transductive |
| GAT [3] | learned attention | medium (memory grows) | inductive |
| Ours [4] | bounded-memory attention | large (provable bound) | inductive |

## gap 依据（每个 gap → 具体限制）

| gap | from_refs | limitation |
|-|-|-|
| no method jointly optimizes attention and scalability with provable memory bounds | [2], [3] | both GCN and GAT cannot scale beyond 10^5 nodes |