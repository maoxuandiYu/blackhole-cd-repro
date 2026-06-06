# 静态实验结果说明

所有主要静态实验均使用以下 5 个算法随机种子：

```text
42、43、44、45、46
```

LFR 图只生成一次，并由全部算法共同使用，以保证输入一致。

## 数据组

| 数据组 | 节点数 | 性质与配置 |
|---|---:|---|
| Karate | 34 | 真实网络，带社区标签 |
| Football | 115 | 真实网络，带社区标签 |
| LFR-500 | 500 | 合成网络，`mu=0.1、0.3、0.5、0.6` |
| LFR-1000 | 1000 | 合成网络，`mu=0.1、0.3、0.5、0.6` |

逐次运行结果位于：

```text
results/summary.csv
```

均值和标准差位于：

```text
results/statistics.csv
```

## 主要结果

当前比较 6 种方法：

```text
BlackHole、Louvain、Infomap、LabelProp、Spectral、FR+k-means
```

1. Football 上的平均 NMI/ARI：
   - BlackHole：`0.923/0.889`；
   - Louvain：`0.875/0.768`；
   - Infomap：`0.904/0.841`；
   - LabelProp：`0.897/0.807`；
   - Spectral：`0.924/0.897`；
   - FR+k-means：`0.656/0.432`。

2. Spectral 和 FR+k-means 使用真实社区数量作为 `oracle-k`，因此其结果不能与完全无监督算法直接等价解释。Spectral 在 Football 上略高于 BlackHole，但使用了额外的社区数信息。

3. Karate 上，BlackHole 的平均噪声比例约为 `0.124`，说明其 DBSCAN 阶段在很小的图上较敏感。使用已知社区数的 Spectral 和 FR+k-means 在该数据上的表现较高。

4. 当 LFR 的 `mu=0.1` 时，Infomap、LabelProp、Louvain 和 Spectral 几乎都能恢复真实社区。

5. 当 `mu=0.3` 时，Infomap、Louvain 和 Spectral 通常高于 BlackHole；LabelProp 开始出现明显退化。

6. 当 `mu>=0.5` 时，Infomap 和 LabelProp 往往合并为单一大社区，因此 NMI 和 ARI 变为 0。这与 BlackHole 原论文描述的趋势一致。

7. 在 LFR-1000、`mu=0.6` 时：
   - BlackHole 平均 NMI 为 `0.163`；
   - Spectral 为 `0.152`；
   - Louvain 为 `0.110`；
   - FR+k-means 为 `0.103`；
   - Infomap 和 LabelProp 为 `0`。

   但所有方法 ARI 都很低，说明该配置下社区结构已非常难恢复。

8. Louvain、LabelProp 和 Infomap 的速度显著快于 BlackHole。FR+k-means 与 BlackHole 一样需要布局，因此耗时较高。

9. Football 参数敏感性实验显示：
   - 测试范围内 `alpha` 影响很小；
   - pruning 比例影响很小；
   - 增大 `MinPts` 会提高噪声比例，并改变准确率与覆盖率之间的权衡。

## 结果解释注意事项

- BlackHole 中社区编号 `0` 表示噪声。主要对比保留这些节点，同时额外报告排除噪声后的指标。
- Louvain 直接优化模块度，所以模块度指标天然更有利于 Louvain，不能只用模块度判断算法优劣。
- Spectral 和 FR+k-means 使用真实社区数，属于 `oracle-k` 设置。
- 总运行时间包含进程启动和文件读写；BlackHole 的结构化结果还记录了布局和 DBSCAN 阶段时间。
- 当前实验用于课程规模的算法复现和趋势分析，不代表复现了原论文中最大规模的数据实验。
- Karate、Football 是真实网络；LFR-500、LFR-1000 是合成基准。
- 当前 10 个数据配置、6 种方法和 5 个种子，共形成 300 次静态运行。
