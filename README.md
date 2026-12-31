# System Delivery · 业务系统开发、试测与交付

一套给开发者和 AI 编程助手共用的中文工作流程。用一条业务记录贯穿需求、实现、试用、验收和发布，再把线上问题变成能重复运行的回归用例。

**从一个常见问题开始。** 某项基础分 19，加 2，扣 3，上限 20。学生在首页看到 17，辅导员导出的表格里却是 18。要先查公式、接口还是缓存？[完整案例](references/college.md) 演示如何用同一条申报记录找到第一个算错的环节，以及怎样保护已经发放的历史结果。

[快速开始](#快速开始) · [给编程助手的任务](#给编程助手的任务) · [验收清单](assets/checks.csv) · [试测与反馈](references/pilot.md) · [MIT 许可](LICENSE)

## 适用范围

适合涉及多人协作、审批、计分、批量导入和文件归档的业务系统。案例来自学院综合测评系统的开发实践，已改用虚构场景。这里发布的是技能说明、模板与检查工具，仓库不包含业务系统源码、数据库、真实名单、真实附件或部署凭据。

| 遇到的问题 | 从哪里开始 | 要拿到的结果 |
|---|---|---|
| 接手一个有多份源码和安装包的项目 | [技能入口](SKILL.md) | 核对源码修订、交付文件、运行组件与浏览器资源 |
| 制度文字难以直接写成代码 | [需求与实现](references/build.md) | 可手算样例、角色权限和状态变更表 |
| 单测通过，但用户实际操作失败 | [验证流程](references/verify.md) | 复现步骤、首个差异点、修复前后证据 |
| 准备邀请少量真实用户试用 | [试测与投用](references/pilot.md) | 试用任务、停止条件和反馈记录 |
| 需要部署、升级或回退 | [发布与恢复](references/release.md) | 精确制品、验证结果、恢复与对账方案 |
| 跨天协作、复盘故障 | [工作记录模板](assets/worklog.md) | 下一位接手者可以继续验证的具体步骤 |

## 快速开始

阅读文档无需安装依赖。运行检查工具建议使用 Python 3.10 或更新版本，只用标准库。下面的命令在仓库根目录执行。系统将 Python 3 命名为 `python3` 时，把命令里的 `python` 换成 `python3`。

```bash
git clone https://github.com/Xia0xiaoshuan/system-delivery.git
cd system-delivery
python -m unittest discover -s tests -v
```

看到 `Ran 5 tests` 和 `OK` 表示检查工具通过了合成样本测试。测试使用临时目录，不连接服务器。它会故意尝试错误分数、被删掉的必测项、错误环境、失配的摘要和被替换的附件，确认检查工具能拒绝它们。实际业务的验收需要另行执行。

### 作为项目技能使用

把整个仓库克隆到目标项目的 `skills/system-delivery`，保留相对目录结构。若只想保留文件，可下载源码 ZIP 并把解压后的目录命名为 `system-delivery`。已有同名技能时先比较差异。

```bash
git clone https://github.com/Xia0xiaoshuan/system-delivery.git skills/system-delivery
```

在支持项目指令的工具中，将下面这句话追加到目标项目的 `AGENTS.md`，保留已有约定。也可以直接把 [SKILL.md](SKILL.md) 的路径交给能读取本地文件的助手。是否自动加载取决于使用的客户端。

> 接手需求、修复、试测或发布工作时，先读 skills/system-delivery/SKILL.md，按当前任务选取步骤。保留现有数据和未提交修改，分开报告已验证和未验证的结果。

## 给编程助手的任务

**接手排查**

> 阅读 skills/system-delivery/SKILL.md。先只读核对工作目录、交付包和实际运行版本，列出已有证据能证明什么。找不到运行环境时标为未核验，不执行部署。

**修正计分**

> 在隔离数据上复现基础分 19、加 2、扣 3、上限 20 的差异。沿申报、流水、预览、排名和导出定位第一个分歧。先补失败测试，再做最小修复，确认历史快照不变。

**准备试测**

> 设计两个业务范围、三类角色的试用任务。分别说明首批开放前要检查什么、试测后要收集什么、正式投用仍缺哪些证据。不要使用真实名单或执行正式发放。

## 三个检查工具

所有脚本只读取输入，成功返回 0，发现问题或参数无效时返回非零。先复制模板，原始模板是检查基线。把当前工作目录之外的真实测试结果留在受控位置。以下示例使用默认忽略的 `runs/`。

```bash
python -c "from pathlib import Path; import shutil; p=Path('runs/demo'); p.mkdir(parents=True); [shutil.copyfile(Path('assets')/f,p/f) for f in ('checks.csv','scores.csv','worklog.md')]"
```

上面的命令遇到已有的 `runs/demo` 会停止，避免覆盖上轮记录。下一轮换一个目录名。未填写的模板会按预期检查失败。

### 1. 核验验收记录

```bash
python scripts/check_release.py runs/demo/checks.csv --version v1-TEST --target pilot-lab --profile pilot
```

| 模式 | 使用时点 | 必测范围 |
|---|---|---|
| `pilot` | 一轮试测结束后 | 13 项，包括环境隔离、退回补正、并发审批、浏览器、文件归属和真实反馈 |
| `release` | 正式候选版本验收，默认模式 | 16 项，额外要求恢复、容量和切换演练 |

每次正式验收另建目录，使用对应的正式候选版本和环境标识。保留模板中的编号、阶段和要求，新增用例使用新编号。填写步骤如下。

1. 在 `version` 写被测版本，`environment` 写真实测试环境。隔离、目标机、恢复、切换四类条目要匹配 `--target`。
2. 用 `actual` 写实测结果。状态可填 `PASS`、`FAIL`、`BLOCKED`、`SKIP` 或 `NOT_RUN`。必测项只有 PASS 才通过。
3. 每个 PASS 对应一份非空、已脱敏的证据。假设文件在 `runs/demo/evidence/flow.txt`，CSV 中写 `evidence/flow.txt`。用下面的命令取摘要，填入 `sha256`。

```bash
python -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('runs/demo/evidence/flow.txt').read_bytes()).hexdigest())"
```

`F02: missing baseline case` 表示缺少退回补正用例。`T01: wrong target` 表示目标环境对不上。`SHA256 mismatch` 表示需要追查文件是否变动。不要直接重填摘要来消除报错。工具能核对清单与文件，无法证明证据内容真实，也不会批准上线。

### 2. 核对板块净分

将真实计算结果填入 [scores.csv](assets/scores.csv) 副本的 `actual` 列，其他列保持不变。扣分输入使用非负数，净分允许负数，支持两位小数。

```bash
python scripts/check_scores.py runs/demo/scores.csv
```

7 个样例覆盖先扣后封顶、恰好封顶、超限、负分、小数、零分和自定义上限。若得到 `net-first: expected 18, observed 17`，先检查是否过早封顶。此工具只验证板块汇总，数据来源、排名并列和历史快照另行检查。

### 3. 回读个人与批量资料包

```bash
python scripts/check_college_zip.py runs/demo/result.json runs/demo/one.zip runs/demo/all.zip runs/demo/screen.png runs/demo/proof.pdf
```

只接受 [双附件样例约定](references/college.md) 的可信、自建小型 ZIP。检查一名申请人的 PNG 与单页 PDF、嵌套包归属、任务状态、原件摘要和页图标识。该命令需要自行提供五个输入文件，仓库中的 [离线测试](tests/test_delivery.py) 展示如何合成样本。多名申请人都有附件时需要另建逐人预期清单。

## 如何迁移到其他项目

例如把审批对象改成报销单，计分流水改成费用流水，定稿批次改成结算批次。保留权限、重试、冻结、归属和恢复检查，重新定义金额精度、审批条件和附件格式。业务差异大时，在独立分支同步调整模板、检查脚本与测试，不把不适用的项目填成通过。

提交问题或改进时，请附最小合成输入、执行命令、预期与实际结果。修复后运行上面的测试。不要提交真实人员数据、原始日志、私密地址、凭据或业务归档。

## 许可

[MIT License](LICENSE) · Copyright © 2026 Xia0xiaoshuan
