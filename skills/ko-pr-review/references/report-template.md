# Report template

Read this when writing a medium or heavy report. A light report uses the short list under “Output Shape” in SKILL.md. Omit a section only when its trigger did not apply.

```text
代码评审：PASS / BLOCK / UNVERIFIED — 可 Approve / 不通过 / 代码证据不足
交付状态：READY / BLOCKED / WAITING / UNVERIFIED / NOT_APPLICABLE — 具体条件及来源

需求核对：来源（用户请求 / 任务 / 规格文件，读不到或不存在时写明）；满足 n 条；其余逐条写：原文 -> 状态（部分 / 缺失 / 做错 / 延后 / 未核实）-> 发现编号、延后依据或所缺证据

评审档位：轻 / 中 / 重 — 自动选择 / 用户指定；脚本建议与理由；调整过写原因；指定档位低于建议时写未覆盖的风险

审核轮次：
- Cycle ID / stable change key / PR container key when applicable: ...
- Review round: n/7
- Escalation: not required / HUMAN_CONFIRMATION_REQUIRED

范围身份：
- 原始意图（来源）: ...
- 模式与精确 diff: ...
- Resolved revision / PR base-head: ...
- 文件数与 staged/unstaged/untracked；未推送提交 n（纳入 n / 排除 n）: ...
- diff 规模: <shortstat>（第 2 轮起附上一轮数字与增长单元）
- 覆盖: reviewed n / skipped n（逐个原因）/ excluded n（逐个原因）
- 范围漂移: 无 / 单元 -> 引入提交 -> 处置（回退 / 拆分）
- 评审规则基线: 来源@完整 SHA；规则文件 -> 适用路径 / 无适用规则 / 未核实原因

评审结果：
- must_fix: 无
- should_fix: 无
- suggestion: ...（既有问题单列在下方，不重复计入）
- accepted: ...
- 既有问题（pre-existing，不阻断）: 无 / 最多 3 条，最严重在前，另有 n 条
- 每条发现标成因：introduced / regression（引用被删或被削弱的原行及其替代）/ pre-existing
- 新发现来源（第 2 轮起）: introduced-by-fix (<sha>) / missed-earlier（自 <sha> 起存在）

热点扫描：
- 单元 -> 不变量 -> 适用行 / 检查格 n（ok n / defect n / unreachable n / 未查 n）/ 检查方式（阅读 n / harness n / 测试 n）；无热点时写“无”；只写文字描述视为未扫描

脚本提示（static_leads.py）：
- 提示 n 条；逐条、逐个值写：提示 -> confirmed（发现编号）/ rejected（反证位置）/ pending（缺什么）；0 条写“无提示”，没跑写原因

攻击面与安全检查：
- 文件 -> 攻击面（输入 / 查询 / 鉴权 / 会话与状态 / 外部调用 / 加密与密钥 / 日志与错误输出）；无则写“无”
- 安全类别 -> clean（守卫与位置）/ finding（发现编号）/ n/a（原因）；逐类列出，漏列类别视为未扫描；required 单元无攻击面时写“无攻击面”

关键证据：
- 行为或风险 -> 生产路径 -> 证据等级与结果

验证结果：
- 命令 | cwd | revision/artifact | exit | passed/failed/skipped | evidence level
- Remote checks: 平台 required 集合及来源 / 项目明确 gate（审批/合并/QA/发布）/ advisory；各项通过/失败/等待/未启动/无法读取
- PR 评审线程与 bot: not applicable / 未解决 thread n、CHANGES_REQUESTED 评审人、bot 发现 -> 裁决（confirmed / rejected / pending）
- Merge gate: not applicable / ready / conflict / stale（base 重叠文件）/ protection / missing review / unresolved conversation / pending checks / other

证据缺口：
- 无 / ...

影响邻接：
- 改动单元 -> 未改邻接（调用方 / 消费方 / 存储 / 外部接口）-> 检查内容；共享基础件另列第二跳与未覆盖消费方数量；无则写“无邻接”

独立评审（触发时）：
- panel: none / quick / full；verdict_kind: independent / consolidated-recheck
- 评审员（派发编号）-> 角度 -> hotspot -> 独立结论（confirmed n / pending n / rejected n）
- 裁决清单：C<n> -> 来源 -> confirmed(severity, cause) / rejected(反证) / pending(缺什么，是否阻断)
- coverage_gaps；record 路径与 check_review_record.py 结果
- 争议复核（仅触发时）：候选编号 -> 复核者或不可用原因 -> 证据 / 反证 / 缺口及审批影响

按需证据（仅列命中触发条件的项目）：
- 复现与 reviewer 复验步骤 / TDD red-green 日志 / UI 观察（自截 / 同head UI CI / 作者截图+head；缺失影响代码正确性则代码 UNVERIFIED，否则列交付条件）/ 变更图 / design doc 或 ADR

最终判断：
修改是否真实有用：是/否
代码质量是否通过：是/否
影响范围是否可接受：是/否
是否建议当前修改通过：是/否
代码是否可 Approve：是/否及依据
合并/发布是否就绪：独立状态及未满足条件；不将代码批准当 QA/发布通过
判定规则：代码 PASS / BLOCK / UNVERIFIED 与交付状态各自的触发条件
```
