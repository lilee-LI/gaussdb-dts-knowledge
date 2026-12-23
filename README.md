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

## 快速运行

```bash
# 1. 采集并按时间切分（防泄漏）
python pipeline/collect.py --repo D:/lxm/code/openGauss-server --domain tablecmds_ddl --max-train 20 --max-holdout 6

# 2. 抽取原始 Incident Records
python pipeline/extract.py --split knowledge/splits/tablecmds_ddl.json --repo D:/lxm/code/openGauss-server

# 3. 自动清洗（剔除笔误/低级编码错误/无架构信号单）+ 跨模块聚类晋升（0 LLM）
python pipeline/clean.py --repo D:/lxm/code/openGauss-server --min-evidence 2
python pipeline/cluster.py

# 4. 蒸馏为 v3 手册（推荐 Agent 原生 --export-prompt / --input-json；或用 --runner 批跑）
python pipeline/synthesize.py --domain tablecmds_ddl --repo D:/lxm/code/openGauss-server --max-records 0 --min-evidence 2
python pipeline/synthesize.py --promoted-l1 --repo D:/lxm/code/openGauss-server

# 5. 独立反方事实核查（校验语义/极性/范围准确性）+ 自动裁剪 + 严格防腐校验
python pipeline/factcheck.py --pack knowledge/domains/tablecmds_ddl/knowledge.md --repo D:/lxm/code/openGauss-server --export-prompt /tmp/fc.txt
python pipeline/clean.py --repo D:/lxm/code/openGauss-server --min-evidence 2 --apply
python pipeline/verify.py --repo D:/lxm/code/openGauss-server --require-witness --min-evidence 2 --strict
python pipeline/coverage.py

# 5. 分级路由查询（开发 Agent / PR Diff / 测试 Agent / 挖洞盲审隔离）
python runtime/router.py --mode dev --file src/gausskernel/optimizer/commands/tablecmds.cpp --format prompt
git -C D:/lxm/code/openGauss-server diff | python runtime/router.py --mode dev --diff - --format prompt
python runtime/router.py --mode test --domain tablecmds_ddl --format prompt
python runtime/router.py --mode test --domain tablecmds_ddl --blind --format prompt

# 6. 用本地 Claude CLI 跑时间切分 holdout 抗随机 A/B (+安慰剂 C 臂)
python eval/run_ab.py --split knowledge/splits/tablecmds_ddl.json --repo D:/lxm/code/openGauss-server --k 2 --max-cases 5 --out knowledge/eval_tablecmds_ddl.json
```
