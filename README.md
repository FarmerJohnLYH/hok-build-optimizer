# 王者荣耀数值出装优化器 · HOK Build Optimizer

面向中国正式服的版本感知型 Agent Skill。以英雄技能和装备数值为输入，通过可审计的数学模型和组合搜索求解最大输出、最大生存与均衡出装。大模型负责检索、核验与建立英雄适配器，Python 负责实际数值计算。

当前版本：**v0.1.0**（2026-12-30）。不是官方工具，不提供外挂，也不宣称已实测覆盖所有英雄。

## 使用 Skill

将本仓库作为 Agent Skill 安装或导入到支持 `SKILL.md` 的代理环境中。入口：[SKILL.md](SKILL.md)。

调用示例：

- 使用 hok-build-optimizer 分析当前国服正式服伏鹤的三套最优出装。
- 对指定的英雄、阵容、分路和 12,000 金币预算，重新计算 Pareto 前沿，并与最新高分段出装比较。

每次分析都重新获取最新版本及数据；近期实战最强出装是对照基准，而不是直接替代数学优化。若数据无法确认，必须标记 provisional 并明确假设。

## 本地运行

需要 Python 3.10+，仅使用标准库。

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/optimize.py --data references/fuhe-s46.json --model scripts/fuhe.py --allow-provisional --out result.json
```

伏鹤 S46 示例采用六神装（一双鞋）、12,000 金币、8 秒战斗窗口；候选池 33 件，枚举 474,684 套合法组合，得到 53 个非支配方案。所有伤害/生存数值为假设模型的理论值，不是游戏内实测。

获取当期数据（先人工确定正式服最新赛季及公告链接）：

```bash
python3 scripts/sync_sources.py --out snapshots/current --details --season "<season>" --patch-url "<official-patch-url>"
python3 scripts/prepare_catalog.py --snapshots snapshots/current --out catalog.json
```

按 `references/modeling.md` 编写本英雄适配器，再运行：

```bash
python3 scripts/optimize.py --data verified.json --model hero_adapter.py --out result.json
```

`verified` 需要独立核验和证据，不是程序自动认证。当前尚未提供每一位英雄的完整适配器，也没有自动采集并核验所有高分段出装的接口。数据同步受公开源可访问性影响；公告、装备被动及技能机制需交叉校验。

## 结构

| 路径 | 内容 |
|---|---|
| SKILL.md | 版本门禁、数据检索、SOTA 对照、建模与验收 |
| scripts/sync_sources.py | 公开数据源快照及证据清单 |
| scripts/prepare_catalog.py | 实体归一化、来源冲突保留 |
| scripts/optimize.py | 通用约束枚举、Pareto 求解 |
| scripts/fuhe.py | 伏鹤示例适配器 |
| references/fuhe-s46.json | 历史版本暂定示例数据 |
| references/modeling.md | 指标与数学模型 |
| references/sources.md | 数据源与质量要求 |
| scripts/test_optimizer.py | 单元测试 |

## 目标函数

- 最大输出：max D(x)
- 最大生存：max S(x)
- 均衡：max min(D(x)/Dmax, S(x)/Smax)

所有解均依赖具体战斗场景、候选装备、合法性、预算、技能机制及数据版本。模型遗漏时不应宣称全局最优；应进行敌方防御、真伤、重伤、装备主动与叠层等敏感性测试。

## 许可证与数据

自制代码和文档采用 MIT 许可证。游戏名称、装备名称、游戏数值等属于其各自权利人；本项目不附带全量第三方数据库、游戏美术资源或游戏程序。引用来源见 [数据来源](references/sources.md)。
