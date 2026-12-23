# GaussDB DTS 知识库 v5

先对历史 DTS 建立事故基线，再按新增或修订的故障模式更新知识。Python 3.10+，运行时只依赖标准库和 Git。正式知识仍是 OKF Markdown，开发、Review 和测试继续使用 [router.py](runtime/router.py)。

## 1. 导入历史工单，查看候选模式

以下命令在项目根目录运行。示例使用独立的 `knowledge-prod` 目录，避免演示语料混入实际数据。后续命令沿用同一个目录。

```powershell
$repo = 'D:/lxm/code/openGauss-server'
$kb = './knowledge-prod'
python pipeline/learn.py --repo $repo --knowledge-dir $kb --mode historical --tickets D:/exports/history.jsonl --cutoff-date 2026-01-01
```

输入支持 JSONL、JSON 数组或 `{"tickets":[...]}`。每行一张工单。真实数据按内部字段名映射为以下结构。

```json
{"dts_id":"DTS-101","closed_at":"2025-09-08","domain":"tablecmds_ddl","version":"V1","title":"并发重建时分区索引异常","symptom":"后端异常退出","trigger_conditions":"分区表并发写入和重建","dev_rca":"交换期间对旧索引分区保护不足","mechanism":"分区索引交换的并发保护","fix_shape":"调整父索引和分区锁模式","files":["src/common/backend/catalog/index.cpp"],"functions":["index_concurrently_part_swap"],"mr_commits":[]}
```

- 必须有 `dts_id` 或 `ticket_id`，以及标题、现象、复现、根因、修复说明或代码片段等实际内容。按时间切分时还需要可判定的日期。支持 `closed_at`、`commit_date`、`date`。
- 可附 `severity`、`repro`、`expected_result`、`actual_result`、`test_gap`、`symbols`、`diff_excerpt`、`domains`、`duplicate_of`、`patch_id`。支持别名 `scenario`、`root_cause`、`solution`。建议上游只导出已结单记录。`status` 为新建、处理中、无效、重复等[排除状态](config/patterns.json)时，保留原始记录和关联关系，跳过学习。状态缺失或不在排除列表的记录继续参与内容筛选。
- 同一张工单只补充根因或更新状态时可沿用已知责任田。已发布知识引用的工单变为排除状态时，严格校验会报错，需重新审查引用。
- 有 MR 时可加 `--link-git` 从本地仓库补充提交日期、文件和差异，同时按完整代码增删内容识别重复补丁。只导入文本时可省略。未指定责任田时按 [配置](config/domains.json) 推断，未匹配记录进入 `unassigned`。
- 按工单号、明确重复关系、共享提交、补丁标识合并投票。旧版 Git 记录和新工单可共存。共用一次提交的不同工单会被保守地视为同一组。若没有关联信息，无法自动识别所有回合提交。
- `--cutoff-date` 当天及以后的关联事故整组保留在 `holdout/tickets.jsonl`，不参与学习。已保留的单不会随增量回流。若新关联把已经训练的事故连到保留集，导入会报错，需在独立目录重新切分。
- 不提供 `--tickets` 时只使用现有 `evidence/*.jsonl`。原有 `collect.py` 和 `extract.py` 可继续用于 Git 样本采集，历史工单导入无需先抽取 Git 样本。

不指定 `--execute` 或 `--work-dir` 时，导入、统计、聚类、计划和验证均在本地完成，不调用模型，也不改正式知识。报告按独立事故统计根因、触发、复现、修复方式和测试缺口的填写情况，列出归一化后原文相同的高频项。先查看 [本仓挖掘报告](knowledge/mining_report.md)、[候选清单](knowledge/learning_plan.json) 和 [未充分印证记录](knowledge/incubator.json)。

## 2. 完成存量蒸馏与审查

有两种执行方式。每个任务对应一个作用域内的一个模式，默认取最多 12 个独立事故。按 `--limit` 分批推进并重复运行，已完成且证据未变化的任务会自动跳过。

**使用命令行模型**

```powershell
python pipeline/learn.py --repo $repo --knowledge-dir $kb --mode historical --execute --limit 10 --runner "your-synthesis-cli" --reviewer "your-review-cli"
```

runner 约定为标准输入读取提示词，标准输出返回 JSON。也可设置 `DTS_KB_LLM_CMD`。未指定 runner 时使用本地 Claude CLI，未指定 reviewer 时独立调用一次同一 runner。执行前确认所选模型可接收工单数据。自动执行会缓存任务文件到知识目录的 `.learning_work/`。

**使用当前宿主 Agent**

```powershell
python pipeline/learn.py --repo $repo --knowledge-dir $kb --mode historical --work-dir ./review-work --limit 10
```

1. 按 `review-work/<任务号>/<签名前缀>/proposal.json` 内的提示词生成同目录的 `proposal.answer.json`。保留原 `fingerprint`，填写 `decision` 和 `items`。若证据不支持规则，填写 `{"fingerprint":"原值","decision":"no_rule","reason":"具体原因"}`。
2. 重跑同一命令导出 `review.json`。独立审查者核实每条规则、例外和用例，写入 `review.answer.json`，携带该审查文件的 `fingerprint` 和 `verdicts`。
3. 再次运行同一命令。程序只发布通过复核的任务。失败详情见 `learning_failures.json`，过期答复与审查失败不会覆盖原知识。修改提案后应对新指纹重新审查。自动执行也复用已缓存的答复，需重试时将对应任务的错误答复移出该目录。
4. `pending_patterns` 为尚未完成的模式总数。只完成一批时继续运行存量命令。没有共同约束的候选应明确说明原因，无需强行产出规则。

可用 `--domain tablecmds_ddl`、`--domain __global__`、`--pattern <模式键>` 定向执行。详情见 [学习与发布约定](DESIGN_PLAN.md)。

## 3. 后续增量

```powershell
python pipeline/weekly_sync.py --repo $repo --knowledge-dir $kb --tickets D:/exports/this_week.jsonl --min-delta 5
python pipeline/weekly_sync.py --repo $repo --knowledge-dir $kb --min-delta 5 --work-dir ./review-work
```

也可用 `learn.py --mode incremental` 或给周更命令增加 `--execute`。周更读取本地导出文件，不自行连接 DTS 服务或创建定时任务。每次重算本地统计，模型仅处理满足条件的变化模式。已有模式默认按责任田累计 5 个新建或修订的独立事故触发，可通过 `--min-delta 1` 立即复核。基线形成后新获得独立印证的模式可提前进入复核。

存量计划为 `learning_plan.json`，增量计划为 `incremental_plan.json`。保留 `learning_state.json`、原始证据、保留集和正式知识包，才能正确续跑。[覆盖率报告](knowledge/coverage.json) 中 `fully_processed_records` 表示所有关联模式都已处置的记录数，`cited_independent_incidents` 表示被正式知识实际引用的独立事故数。

## 4. 验证与消费

```powershell
python -m unittest discover -s tests
python pipeline/verify.py --knowledge-dir $kb --repo $repo --require-witness --min-evidence 2 --strict
python runtime/router.py --knowledge-dir $kb --mode dev --file src/common/backend/catalog/index.cpp --format prompt
python runtime/router.py --knowledge-dir $kb --mode test --domain tablecmds_ddl --format prompt
```

可用 `python tests/benchmark_history.py` 在临时目录复现 2 万张模拟单的导入、抽样、断点、无变化周更和新增一单检查。脚本使用本地模拟答复，不测模型提炼质量。`holdout/tickets.jsonl` 只做事故隔离，纯文本工单需另行标注参考答案。源码效果评估需要有修复提交的 Git 切分集。

效果验收使用 [dts-kb-eval](skills/dts-kb-eval/SKILL.md)。位置命中只能进入根因复核队列。缺少真实根因复核、可验证的独有增益引用或有效负对照时，评估不会发出 GO。旧评估报告保留其原始版本和口径。
