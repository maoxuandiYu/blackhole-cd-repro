# 论文数据集准备说明

## 正式数据集

正式实验固定使用以下四组在 BlackHole 论文或作者代码中出现的数据：

| 数据集 | 来源 | 论文规模 | 本项目规模 | 真值 |
|---|---|---:|---:|---|
| Football | BlackHole 作者仓库、论文示例 | 115 节点、613 边 | 115 节点、613 边 | 12 个社区 |
| DBLP | SNAP `com-DBLP`、论文表 III | 317080 节点、1049866 边 | 317080 节点、1049866 边 | 无 |
| Amazon | SNAP `com-Amazon`、论文表 III | 334863 节点、925872 边 | 334863 节点、925872 边 | 无 |
| LFR-50K | BlackHole 作者仓库 `Data/50000` | 50000 节点、平均度约 40 | 50000 节点、1011887 条无向边 | 22 个社区 |

DBLP 和 Amazon 均使用完整网络，没有抽样。LFR 原始文件双向记录无向边，
因此原始文件约有 202 万行；规范化后去除重复方向，得到 1011887 条无向边，
实际平均度约为 40.48。

## 目录结构

每个 `datasets/processed/<数据集名>/` 目录包含：

- `edges.txt`：连续编号、去重、无自环的无向边；
- `node_mapping.tsv`：新编号与原始编号的对应关系；
- `ground_truth.tsv`：真实社区，仅 Football 和 LFR 提供；
- `metadata.json`：规模、来源和校验信息。

正式实验配置为 `configs/paper_experiments.json`。 Karate、LFR-500 和
LFR-1000 仅保留作代码调试和预实验，不进入正式论文结果。

Football 运行全部六种方法。LFR-50K 具有社区真值，除复杂度过高的
NetworkX FR+k-means 外运行其余五种方法。DBLP 和 Amazon 没有完整社区
真值，正式配置运行 BlackHole、Louvain、Infomap 和 Label Propagation；
不在这两个大型网络上运行依赖 `oracle-k` 的 Spectral 和 FR+k-means。
这些限制必须在报告中明确说明，不得把未运行的方法写成已获得结果。

## 可复现准备命令

```powershell
python scripts/prepare_paper_datasets.py
```

该命令只下载、转换和校验数据，不运行任何社区发现算法。
