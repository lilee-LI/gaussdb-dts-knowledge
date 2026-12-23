# gaussdb-dts-knowledge

从零设计的 **Agent 无关（Agent-Agnostic）** GaussDB/openGauss DTS 知识蒸馏、OKF v0.1 分层存储、路由消费与效果证伪 Skill 工程（Python 3 标准库零依赖）。

- **主 Skill**：[SKILL.md](SKILL.md)（`gaussdb-dts-knowledge` — 统一编排采集、宿主 Agent 原生蒸馏、OKF 落盘、防腐校验与 Dev/Test 路由）
- **验证子 Skill**：[skills/dts-kb-eval/SKILL.md](skills/dts-kb-eval/SKILL.md)（`dts-kb-eval` — 宿主 Agent / 独立子 Agent 盲评 A/B/C 对比验证与 GO/NO-GO 门禁，无需强绑 Claude CLI）

## 三层作用域知识架构（OKF v0.1 纯 Markdown 存储）

- **根目录索引** (`knowledge/index.md`)：遵循 Open Knowledge Format (OKF v0.1) 渐进式披露规范（`okf_version: "0.1"` + 各层 `index.md`），零 `.json` 冗余文件，人机共读。
- **L1 通用知识** (`knowledge/global/knowledge.md`): 全仓生效的本仓私有共性，编码/Review/挖洞默认加载。
- **L2 责任田知识** (`knowledge/domains/<domain>/knowledge.md`): 按责任田批量归纳的跨文件耦合、私有契约、测试配方与误报豁免，命中责任田模块时精确引用。
- **L3 文件知识** (`knowledge/files/<slug>.md`): 绑定到具体源码文件的局部约束，仅精确触及该文件时按需挂载。

加载公式：`实际注入 = L1（必载） + 命中的 L2（按责任田） + 命中的 L3（按文件）`。

## 双模企业级学习架构（历史大数据冷启动 + 每周增量批处理）

1. **模式一：历史存量大数据统计冷启动（适用 2 万+ 历史 DTS）**
   - `pipeline/mine.py`（0 LLM）：全量自动清洗噪声后，离线挖掘**高频共变耦合文件图（Support + 置信度）**、**核心文件/函数雷区热力榜**（客观决定 L3 归属）、**特性×特性正交爆雷矩阵**，并为每个模式簇做代表性分层抽样，将统计骨架注入 LLM 蒸馏，避免逐单流水账和过拟合。
2. **模式二：日常每周增量批处理（Weekly Sync）**
   - `pipeline/weekly_sync.py`：每周拉取新增 DTS → 自动清洗 → 仅当模块未蒸馏有效增量达到阈值（默认 `>= 5` 单）或孵化池跨模块晋升新 L1 时触发定向“补厚”蒸馏 → 全仓代码见证防腐体检 → 输出 `knowledge/weekly_digest_<YYYY-Www>.md` 周报。

## 快速运行

```bash
# 1. 采集并按时间切分（防泄漏）
python pipeline/collect.py --repo D:/lxm/code/openGauss-server --domain tablecmds_ddl --max-train 20 --max-holdout 6

# 2. 抽取原始 Incident Records
python pipeline/extract.py --split knowledge/splits/tablecmds_ddl.json --repo D:/lxm/code/openGauss-server

# 3. 自动清洗 + 跨模块聚类晋升 + 历史大数据统计挖掘（0 LLM）
python pipeline/clean.py --repo D:/lxm/code/openGauss-server --min-evidence 2
python pipeline/cluster.py
python pipeline/mine.py

# 4. 蒸馏为模块化工程手册（自动注入 mine.py 统计骨架；支持 Agent 原生或 --runner 批跑）
python pipeline/synthesize.py --domain tablecmds_ddl --repo D:/lxm/code/openGauss-server --max-records 0 --batch-size 20 --min-evidence 2
python pipeline/synthesize.py --promoted-l1 --repo D:/lxm/code/openGauss-server

# 5. 每周增量同步（刷新挖掘/聚类/周报，加 --execute 自动执行待补厚模块蒸馏）
python pipeline/weekly_sync.py --repo D:/lxm/code/openGauss-server --min-delta 5 --min-evidence 2

# 6. 独立反方事实核查 + 严格防腐校验
python pipeline/factcheck.py --pack knowledge/domains/tablecmds_ddl/knowledge.md --repo D:/lxm/code/openGauss-server --export-prompt /tmp/fc.txt
python pipeline/verify.py --repo D:/lxm/code/openGauss-server --require-witness --min-evidence 2 --strict
python pipeline/coverage.py

# 7. 分级路由查询（开发 Agent / PR Diff / 测试 Agent / 挖洞盲审隔离）
python runtime/router.py --mode dev --file src/gausskernel/optimizer/commands/tablecmds.cpp --format prompt
git -C D:/lxm/code/openGauss-server diff | python runtime/router.py --mode dev --diff - --format prompt
python runtime/router.py --mode test --domain tablecmds_ddl --format prompt
python runtime/router.py --mode test --domain tablecmds_ddl --blind --format prompt

# 8. 严格配对 A/B/C 盲测验证（仅在 A/B/C 全部解析成功的配对试次上判定 GO/NO-GO，并区分 In-Scope / Out-of-Scope）
python eval/run_ab.py --split knowledge/audited_splits_large/tablecmds_ddl_v4.json --repo D:/lxm/code/openGauss-server --k 1 --max-cases 9 --max-negatives 4 --out knowledge/eval_v4_claude_tablecmds_ddl.json
```
