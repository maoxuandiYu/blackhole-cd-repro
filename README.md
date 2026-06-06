# BlackHole 社区发现算法复现项目

本项目复现以下论文及其作者公开实现：

> S. Lim, J. Kim, and J.-G. Lee, “BlackHole: Robust Community Detection
> Inspired by Graph Drawing,” ICDE 2016.

未经修改的作者仓库保存在 `third_party/BlackHole-original/`，对应提交为：

```text
d3f3b81fcb1fe47a2773e8d575f37beae4a9fc25
```

作者仓库地址：

```text
https://github.com/kaist-dmlab/BlackHole.git
```

## 目录结构

- `blackhole/`：经过最小工程修复的 BlackHole C++ 复现版本。
- `third_party/BlackHole-original/`：未经修改的作者原始代码。
- `datasets/raw/`：作者仓库附带的 Karate 和 Football 原始数据。
- `datasets/processed/`：清洗、连续编号后的静态实验数据。
- `datasets/dynamic/`：动态图加分实验的连续快照。
- `scripts/`：数据处理、算法运行、评价、汇总和绘图脚本。
- `configs/`：静态实验、敏感性实验和动态图实验配置。
- `results/`：逐次运行结果及汇总统计。
- `figures/`：由绘图脚本生成的 PNG 和 PDF 图表。

## 数据性质

本项目同时使用真实网络和合成基准，不能把全部数据统称为真实数据：

| 数据组 | 性质 | 来源或生成方法 |
|---|---|---|
| Karate | 真实社会网络 | BlackHole 作者官方仓库附带数据 |
| Football | 真实关系网络 | BlackHole 作者官方仓库附带数据 |
| LFR-500 | 合成基准 | `networkx.LFR_benchmark_graph` |
| LFR-1000 | 合成基准 | `networkx.LFR_benchmark_graph` |
| 动态更新流 | 合成动态图 | 在 LFR-1000、`mu=0.3` 上人工插入和删除节点、边 |

更详细的信息见 [DATA_BASELINES.md](DATA_BASELINES.md)。

## 当前基线

静态实验加入了 BlackHole 原论文中的五类基线：

- Louvain；
- Infomap；
- Label Propagation；
- Spectral Clustering；
- Fruchterman-Reingold 布局 + k-means。

其中 Spectral 和 FR+k-means 使用真实社区数量作为 `oracle-k`。所有算法使用相同的图、节点编号、随机种子集合和评价程序。

动态图实验使用 **每个快照从头重跑 BlackHole** 作为全量重算基线，并与本项目提出的局部增量维护方法比较。

## 环境要求

- GNU Make
- 支持 C++11 的 GCC/G++
- Python 3.10 或更高版本
- `requirements.txt` 中列出的 Python 库

安装依赖：

```bash
python -m pip install -r requirements.txt
```

## 编译 BlackHole

```bash
cd blackhole
make
cd ..
```

Windows 版本采用静态链接，生成的程序不依赖额外 MinGW 运行库。

## 预处理真实数据

```bash
python scripts/preprocess_graph.py --edges datasets/raw/karate.dat --labels datasets/raw/karate_cmty.dat --output datasets/processed/karate --name karate
python scripts/preprocess_graph.py --edges datasets/raw/football.dat --labels datasets/raw/football_cmty.dat --output datasets/processed/football --name football
```

预处理包括：

- 删除自环和重复边；
- 统一为无向边；
- 将节点编号转换为从 1 开始的连续整数；
- 保存新旧节点编号映射；
- 检查真实社区标签是否覆盖所有节点。

## 运行一次 BlackHole

```bash
python scripts/run_blackhole.py --graph datasets/processed/karate/edges.txt --output results/karate/blackhole/seed_42 --seed 42
python scripts/evaluate.py --graph datasets/processed/karate/edges.txt --prediction results/karate/blackhole/seed_42/communities.tsv --ground-truth datasets/processed/karate/ground_truth.tsv --output results/karate/blackhole/seed_42/evaluation.json
```

## 运行一次 Louvain 基线

```bash
python scripts/run_louvain.py --graph datasets/processed/karate/edges.txt --output results/karate/louvain/seed_42 --seed 42
python scripts/evaluate.py --graph datasets/processed/karate/edges.txt --prediction results/karate/louvain/seed_42/communities.tsv --ground-truth datasets/processed/karate/ground_truth.tsv --output results/karate/louvain/seed_42/evaluation.json
```

## 生成 LFR 合成数据

```bash
python scripts/prepare_lfr_datasets.py
```

该命令生成 LFR-500 和 LFR-1000 两组基准。每组包含：

```text
mu = 0.1、0.3、0.5、0.6
```

`mu` 越大，节点连接到其他社区的边比例越高，社区边界越模糊。每个数据目录的 `metadata.json` 保存生成参数和实际使用的随机种子。

## 运行完整静态实验

```bash
python scripts/run_experiments.py --config configs/experiments.json
python scripts/aggregate_results.py
python scripts/summarize_results.py
```

完整静态实验包括：

- 4 个数据组；
- 10 个具体数据配置；
- BlackHole 和 5 个论文基线，共 6 种算法；
- `42、43、44、45、46` 五个随机种子；
- 共 300 次运行。

已完成的结果默认跳过，使用 `--force` 可强制重跑。

## 参数敏感性实验

```bash
python scripts/run_sensitivity.py --config configs/sensitivity.json
```

该实验在 Football 上采用单变量控制方式测试：

- `alpha = 0.001、0.01、0.1`
- `MinPts = 3、5、8`
- `pruning = 0、0.1、1`

每个配置使用 3 个随机种子，共 27 次运行。

## 动态图加分实验

动态实验支持：

- 边插入；
- 边删除；
- 节点插入；
- 节点删除。

初始社区由 BlackHole 产生，后续快照使用受影响节点及其一跳邻域进行局部模块度增益优化：

```bash
python scripts/generate_dynamic_stream.py --config configs/dynamic.json
python scripts/run_dynamic_experiments.py --config configs/dynamic.json
python scripts/plot_dynamic_results.py
```

该方法是“BlackHole 初始化 + 本项目提出的局部增量维护”，不是官方 BlackHole 的增量实现。完整说明见 [DYNAMIC.md](DYNAMIC.md)。

## 生成实验图

```bash
python scripts/plot_results.py
python scripts/plot_dynamic_results.py
```

图表同时输出 PNG 和 PDF，位于 `figures/`。所有实验图均由上述 Python 源代码生成。

## 单次运行输出

每次 BlackHole 运行通常包含：

- `communities.tsv`：节点及预测社区；
- `embedding.tsv`：节点低维嵌入坐标；
- `runtime.json`：运行时间；
- `evaluation.json`：评价指标；
- `config.json`：运行参数；
- `stdout.log`、`stderr.log`：程序日志。

BlackHole 输出的社区编号 `0` 表示 DBSCAN 噪声。评价结果同时报告包含噪声和排除噪声后的 NMI、ARI。

## 相对作者代码的修改

- 修正命令行参数数量检查；
- 增加输入和参数合法性检查；
- 增加显式随机种子；
- 增加明确输出路径；
- 使用静态 Windows 构建；
- 修复 `ClusterPlay.hpp` 中数组释放方式；
- 增加统一运行、评价和结果输出脚本。

力导向布局、Barnes-Hut 近似和 DBSCAN 核心算法仍来自作者实现。

## 验证

```bash
python -m unittest discover -s tests -v
```

当前自动测试共 4 项，均已通过。静态实验、参数敏感性实验和 8 批动态图实验均已完成。
