# 投资人物知识图谱：项目梳理与下一步

更新日期：2026-06-07

## 1. 项目目标

建立近 100 年全球投资大师、优秀基金经理、民间投资高手的知识图谱基础库。

覆盖内容包括：

- 人员信息：姓名、地区、类别、机构、角色、出生卒年
- 人生经历：职业路径、关键事件、代表阶段
- 公司与社会关系：创办机构、任职机构、师承、合作、投资案例
- 投资战绩：长期收益、代表交易、基金记录、重大案例
- 投资风格：价值、成长、宏观、量化、事件驱动、VC、PE、维权等
- 资料入口：官网、书籍、访谈、视频、播客、博客、论文、监管/基金资料
- 图谱导出：人物、候选、资料、关系、战绩、原则、任务节点

## 2. 当前项目资产

核心目录：`investment_kg/`

当前规模：

| 项目 | 数量 |
|---|---:|
| 主表人物 `investors.tsv` | 504 |
| 候选池 `candidate_universe.tsv` | 1524 |
| 总覆盖人物/候选节点 | 2028 |
| 正式资料 `resources.tsv` | 870 |
| 正式关系 `edges.tsv` | 514 |
| 候选级资料 `candidate_resources.tsv` | 2623 |
| KG 节点 `kg_nodes.tsv` | 8760 |
| KG 关系 `kg_edges.tsv` | 7172 |
| 抽取/处理记录 `extraction_runs.tsv` | 51 |

## 3. 主要文件说明

### 主数据

- `investors.tsv`：正式主表，当前 504 人。
- `resources.tsv`：正式人物资料入口，当前 870 条。
- `edges.tsv`：正式人物关系边，当前 514 条。
- `candidate_universe.tsv`：候选池，当前 1524 人/节点。
- `candidate_resources.tsv`：候选级资料入口，保留未入主表对象的来源。

### 质量与任务

- `investor_profile_completeness.tsv`：主表人物完成度。
- `investor_followup_tasks.tsv`：主表人物后续任务。
- `candidate_followup_tasks.tsv`：候选池后续任务。
- `data_quality_report.tsv`：质量检查报告。
- `delivery_manifest.tsv`：交付文件清单。
- `extraction_runs.tsv`：每轮处理记录。

### 派生图谱

- `investor_performance_claims.tsv`：主表人物战绩/案例声明。
- `investor_principles.tsv`：投资原则/语录结构化表。
- `performance_periods.tsv`：战绩时期、基金成立、交易案例、排名等拆分表。
- `kg_nodes.tsv`：统一图谱节点。
- `kg_edges.tsv`：统一图谱关系。
- `investment_kg.sqlite`：SQLite 本地数据库。

## 4. 已完成的关键工作

### 4.1 主库扩容

主表已从早期种子库扩到 504 人。

最近一轮已直接补入 15 个公认遗漏大人物：

- Don Valentine
- Georges Doriot
- Arthur Rock
- André Kostolany
- Li Ka-shing
- Nelson Peltz
- Bill Ruane
- Bernard Baruch
- Michael Price
- Eddie Lampert
- Ginzō Korekawa
- Yoshiaki Murakami
- Cheah Cheng Hye
- Hetty Green
- Whitney Tilson

本轮结果：

- 主表人物：489 -> 504
- 正式资料：854 -> 870
- 正式关系：488 -> 514
- KG：8654/7076 -> 8760/7172

### 4.2 候选池处理

候选池保持 1524，不再盲目扩池。

候选来源覆盖：

| 优先级 | 多来源 | 单来源 |
|---|---:|---:|
| P0 | 15 | 0 |
| P1 | 423 | 5 |
| P2 | 570 | 458 |
| P3 | 0 | 43 |
| P4 | 0 | 10 |

候选池中约 1068 个对象已终态分流为 `remaining_resolved`，不建议继续投入大量精力，除非后续有强来源重新打开。

### 4.3 质量校验

当前质量报告：

| 状态 | 数量 |
|---|---:|
| pass | 23 |
| info | 12 |
| warning | 3 |
| known_gap | 1 |
| fail | 0 |

关键检查：

- TSV 列数检查通过。
- SQLite 已重建。
- KG 悬空 source：0。
- KG 悬空 target：0。

## 5. 当前主要问题

### 问题 1：主表战绩来源不足

当前 `investor_followup_tasks.tsv`：

| 优先级 | 任务 | 数量 |
|---|---|---:|
| P1 | verify_performance_source | 472 |
| P2 | collect_quote_or_principle | 3 |
| P3 | fill_profile_gaps | 29 |

也就是说，主表 504 人里，大多数还缺一手或强二手战绩来源。

### 问题 2：薄档案仍多

主表完成度：

| 档案等级 | 数量 |
|---|---:|
| strong | 1 |
| usable | 285 |
| thin | 218 |

薄档案通常缺：

- 人生经历
- 投资战绩
- 代表案例
- 关系边
- 访谈/书籍/视频/博客/论文资料

### 问题 3：战绩结构化仍偏弱

`investor_performance_claims.tsv` 当前：

| 状态 | 数量 |
|---|---:|
| qualitative_claim | 444 |
| has_quant_or_period_hint | 45 |
| needs_verification | 15 |

证据强度：

| 强度 | 数量 |
|---|---:|
| medium | 309 |
| low | 180 |
| weak | 15 |

下一阶段重点不是继续堆人数，而是把主表人物的战绩证据做硬。

## 6. 下一步执行路线

### P0：修正策略

停止把主要精力放在候选池单来源清理上。

原因：

- 候选池 1524 里噪声较多。
- 主表已到 504，覆盖面够用。
- 真正影响图谱价值的是主表深度和证据强度。

### P1：主表 504 人质量提升

优先处理 `investor_followup_tasks.tsv` 中的 `verify_performance_source`。

每批建议处理 20 人。

每人至少补：

- 1 条战绩来源：基金页、年报、投资者信、官方简历、权威采访、监管文件、机构材料
- 1 条代表案例：基金、公司、交易、投资组合、维权战役
- 1 条关系边：机构、师承、合作、代表投资、被投公司

输出更新：

- `resources.tsv`
- `edges.tsv`
- `investor_performance_claims.tsv`
- `performance_periods.tsv`
- `kg_nodes.tsv`
- `kg_edges.tsv`
- `data_quality_report.tsv`

### P2：薄档案补全

优先处理 218 个 thin profile。

每批建议处理 25 人。

补全字段：

- `life_summary`
- `record_summary`
- `notable_cases`
- `key_relationships`
- `quote_or_principle`
- `source_urls`

目标：

- thin 从 218 降到 150 以下
- usable 从 285 提到 350 以上

### P3：补遗漏大人物第二批

继续人工筛查是否还有明显遗漏。

判断标准：

- 公认历史地位明确
- 有稳定来源
- 能补出机构/关系/战绩
- 不依赖候选池噪声判断

候选方向：

- 全球 VC/PE 先驱
- 亚洲本土投资大师
- 欧洲老牌投资思想家
- 商品/宏观/交易员代表人物
- 维权投资历史人物

### P4：候选池维护

候选池保留，但降优先级。

只做三类操作：

- P1 单来源 5 人清零
- P2 中明显重要者直接提升
- 有强来源的新人物再打开

不建议继续逐个清 458 个 P2 单来源对象。

## 7. 推荐的下一批任务

### 下一批 A：主表战绩来源 20 人

目标：降低 Q032 warning。

执行：

1. 从 `investor_followup_tasks.tsv` 选 20 个 `verify_performance_source`。
2. 搜索官方/基金/监管/访谈来源。
3. 写入 `resources.tsv`。
4. 补 `edges.tsv` 中的代表机构和案例。
5. 刷新派生表和 SQLite。

### 下一批 B：thin profile 25 人

目标：降低 Q030 warning。

执行：

1. 从 `investor_profile_completeness.tsv` 选 25 个 `coverage_tier='thin'`。
2. 补人物经历、战绩摘要、风格、语录。
3. 至少补 1 条正式资料和 1 条关系边。
4. 刷新质量报告。

### 下一批 C：遗漏大人物第二批

目标：继续补明显漏网的高确定性人物。

执行：

1. 人工列 20 个候选。
2. 去重检查 `investors.tsv`。
3. 只加入身份和地位明确者。
4. 每人同步补资源和关系。

## 8. 每轮处理后的固定校验

每轮必须跑：

```bash
python3 investment_kg/scripts/build_candidate_resources_and_tasks.py
python3 investment_kg/scripts/build_investor_profile_audit.py
python3 investment_kg/scripts/merge_investor_source_resources.py
python3 investment_kg/scripts/normalize_resource_types.py
python3 investment_kg/scripts/build_investor_profile_audit.py
python3 investment_kg/scripts/build_investor_derived_knowledge.py
python3 investment_kg/scripts/build_performance_periods.py
python3 investment_kg/scripts/build_kg_export.py
python3 investment_kg/scripts/build_delivery_quality_report.py
```

然后检查：

```bash
awk -F '\t' 'FNR==1{n=NF; next} NF!=n{print FILENAME ":" FNR ":" NF " expected " n}' investment_kg/*.tsv
```

最后重建 SQLite，并确认：

- `investors` 数量
- `resources` 数量
- `edges` 数量
- `kg_nodes` / `kg_edges`
- `data_quality_report` fail = 0
- KG dangling source/target = 0

## 9. 当前结论

项目现在不是“人数太少”的问题，而是“主表质量还不够硬”的问题。

下一阶段优先级：

1. 补主表 504 人战绩来源。
2. 降低 218 个 thin profile。
3. 再补少量公认遗漏大人物。
4. 候选池只维护高信号对象，不再逐个清噪声。
