# 投资人物知识图谱基础库

范围：近 100 年全球投资大师、优秀基金经理、民间投资高手。本版本聚焦**正式人物主图**，用于继续扩展、清洗和导入图数据库。候选池（candidate pool）已于 2026-06-07 移除，不再维护（详见 `extraction_runs.tsv`）。

## 数据声明

本项目数据由 AI 辅助搜索、整理和结构化生成，并经过有限人工校验。由于来源差异、资料时效和抽取误差，内容可能存在遗漏或错误，仅供研究、学习与知识管理参考，不构成投资建议。欢迎通过 Issue 或 Pull Request 提交纠错、补充来源和改进建议。

## 授权

本仓库内容采用 [Creative Commons Attribution-NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/)（CC BY-NC 4.0）授权。

- 允许在非商业场景下使用、复制、改编和分享。
- 使用时需注明出处，并保留本项目链接和授权说明。
- 禁止将本项目内容用于商业产品、商业服务、付费数据集、商业训练数据或其他以营利为目的的用途，除非获得作者额外书面许可。
- 各外部资料、图片、播客、文章和网页仍归原权利人所有；本项目不改变原始来源的权利归属。

## 文件

### 主数据
- `investors.tsv`：正式人物主表（id、中英文名、类别、地区、生卒、机构、角色、风格、战绩摘要、生平、代表案例、关系、原则、置信度、来源 URL）。
- `resources.tsv`：正式人物资料入口（官网、监管申报、基金页、书籍、访谈、播客、博客、论文等）。
- `edges.tsv`：正式人物关系边（创办/任职/师承/合作/代表投资等）。

### 质量与任务
- `investor_profile_completeness.tsv`：主表人物完成度审计与档案等级（thin/usable/strong）。
- `investor_followup_tasks.tsv`：主表人物后续任务账本（指向真实投资人，已完成档案不再产生任务）。
- `data_quality_report.tsv`：交付质量检查与指标。
- `delivery_manifest.tsv`：交付文件清单。
- `extraction_runs.tsv`：每轮处理记录。

### 派生图谱
- `investor_performance_claims.tsv`：人物战绩/案例声明（结构化）。
- `investor_principles.tsv`：投资原则/语录结构化表。
- `performance_periods.tsv`：战绩时期、基金成立、交易案例、排名等拆分表。
- `investor_source_resources.tsv`：由 `investors.source_urls` 反填的资料中间表（被合并进 `resources.tsv`）。
- `kg_nodes.tsv` / `kg_edges.tsv`：统一图谱节点与关系导出。
- `investment_kg.sqlite`：由上述 TSV 导入生成的本地 SQLite 数据库。
- `schema.sql`：SQLite 建表脚本（仅正式图相关表）。

### 本轮批量输入（溯源留存）
- `batch_a_top20_resources.tsv`、`batch_b_*.tsv`、`batch_c_*.tsv`：各轮人工补充的资源/关系/档案补丁输入，已合并入主数据，保留作为溯源。

## 当前规模

| 项目 | 数量 |
|---|---:|
| 主表人物 `investors.tsv` | 518 |
| 正式资料 `resources.tsv` | 981 |
| 正式关系 `edges.tsv` | 664 |
| 战绩声明 `investor_performance_claims.tsv` | 518 |
| 原则/语录 `investor_principles.tsv` | 357 |
| 战绩时期/案例 `performance_periods.tsv` | 81 |
| KG 节点 `kg_nodes.tsv` | 3473 |
| KG 关系 `kg_edges.tsv` | 3116 |
| 处理记录 `extraction_runs.tsv` | 58 |

档案等级：strong 10 / usable 366 / thin 142。（主表 524 → 518 系移除 6 条重复人物记录）

## 构建流水线

每轮数据变更后，按顺序运行：

```bash
python3 scripts/build_investor_profile_audit.py
python3 scripts/merge_investor_source_resources.py
python3 scripts/normalize_resource_types.py
python3 scripts/build_investor_profile_audit.py
python3 scripts/build_investor_derived_knowledge.py
python3 scripts/build_performance_periods.py
python3 scripts/build_kg_export.py
python3 scripts/build_delivery_quality_report.py
python3 scripts/build_sqlite.py
```

合并人工补充批次（幂等，按 id / person+url / 边键去重）：

```bash
python3 scripts/merge_curated_resources.py <batch_resources.tsv>   # 仅资源
python3 scripts/merge_batch_c.py                                   # investors+resources+edges
python3 scripts/merge_batch_b.py                                   # 档案字段补丁+resources+edges
```

共享工具函数在 `scripts/_common.py`（`read_tsv/write_tsv/read_rows/write_rows/edge_key/slug/RESOURCE_FIELDS`）。

## 校验

```bash
# TSV 列数一致性
awk -F '\t' 'FNR==1{n=NF; next} NF!=n{print FILENAME ":" FNR ":" NF}' *.tsv
```

并确认 `data_quality_report.tsv` 中 `fail=0`、KG 悬空 source/target = 0、无重复 id。

## 优先级与下一步

项目当前焦点是**主表深度与证据强度**，不是堆人数：

1. 补主表 518 人的战绩来源（`investor_followup_tasks.tsv` 中 `verify_performance_source`，当前 457）。
2. thin 档案已降至 142（低于 150 目标）；剩余多为冷门/无稳定来源对象，需逐个核实。
3. 再补少量公认遗漏大人物（去重后入主表并同步资源/关系）。

## 致谢

感谢 flomo「知识山峰」的设计，为本项目整体 UI 提供了风格基调。感谢小宇宙《知行小酒馆》投资大师系列专辑和《非共识 20 分钟》大师系列，为投资人物线索、叙事脉络和资料整理提供启发。
