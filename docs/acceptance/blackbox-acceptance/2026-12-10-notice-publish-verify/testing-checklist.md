# 测试检查单 —— blackbox-2026-12-10-notice-publish-verify

被测构建：远端 `fix/notice-publish-verify` @ `60e81af3`（机器 `ushare-play-103`）。

**隔离约束**：本检查单只允许用这四样公开面 —— ① 远端公开日志
`/home/tony/github.com/forchain/logs/UShareIPlay.log`（经 herdr 面板 `w1:pB` 读）；
② 命令投递口 `.agent/commands/<name>.cmd`；③ Appium 只读 HTTP
`http://192.168.8.103:4723`（`/sessions`、`/source`、`/screenshot`）；④ 远端 git HEAD。
**不得**读 diff、`src/`、`tests/`、PR 讨论或任何实现说明。

观察窗口：从注入命令起，到最后一条证据取到为止，最长 12 分钟。

---

## TEST-001 —— 公告真的写进房间

**目的**：证明 AC-001 —— 抽屉「派对公告」那一行从旧文案变成新文案。

**步骤**
1. 取会话 id：`curl -s http://192.168.8.103:4723/sessions`（取 `value[0].id`，记为 `S`）。
2. **写前读**：读 `http://192.168.8.103:4723/session/$S/source`，找
   `resource-id="cn.soulapp.android:id/tv_notice"` 的节点，取它的 `text` 属性 → 记 `BEFORE`。
   若该节点不存在，记 `BEFORE = <absent>`。
3. 注入命令：
   `printf '%s\n' ':notice 验收公告 1648' > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/acc_notice.cmd`
   记录注入时刻 `T0`。
4. 等命令被消费（`.agent/commands/` 里 `acc_notice.cmd` 消失），再等日志里出现写入痕迹
   （`Notice set successfully` 或 `Failed to set notice`），最长 10 分钟。
5. **写后读**：同第 2 步读 `tv_notice` 的 `text` → 记 `AFTER`。

**期望**：`BEFORE ≠ AFTER` 且 `AFTER` = `验收公告 1648`；日志出现
`成功设置notice: 验收公告 1648` 与 `Notice set successfully: 验收公告 1648`。

**证据**：`BEFORE` / `AFTER` 原文与取数时刻；注入命令原文与注入时刻；`.cmd` 消失时刻；
上述日志行的时间戳。

**人工复核**：`herdr --machine ushare-play-103 pane read w1:pB --lines 80 --source recent-unwrapped`
里 grep `验收公告 1648`；抽屉里亲眼看「派对公告」那一行。

**失败处理**：命令无痕迹 → 先核对投递路径与前缀（`:notice`），仍无痕迹记 failed 并停止本项与
TEST-002；`AFTER` 读到旧文案但日志说成功 → **记 failed**（写入没真正落到房间），附 `/source` 原文。

---

## TEST-002 —— 写完之后底板收掉，房间没被挡

**目的**：证明 AC-002 —— 公告板设置底板（网页层）不在屏上，聊天框与消息列表可用。

**步骤**
1. 复用 TEST-001 的 `S`。
2. 读 `http://192.168.8.103:4723/session/$S/source`，检查三件事：
   - `resource-id="cn.soulapp.android:id/webview_soul"` **不存在**（网页底板已收）；
   - `resource-id="cn.soulapp.android:id/tvChat"` **存在**（聊天框可用）；
   - `resource-id="cn.soulapp.android:id/rvMessage"` **存在**（消息列表可用）。
3. 抓一张 `GET /session/$S/screenshot` 存盘，肉眼确认是正常房间页（没有半屏的公告板设置弹层）。

**期望**：三条全部满足；截图是正常房间页。

**证据**：`/source` 中三个 id 的命中与否（附原文片段）；截图文件路径；取数时刻。

**人工复核**：看截图；或自己点开房间看聊天框能不能用。

**失败处理**：底板还在屏上（`webview_soul` 存在）或 `tvChat` / `rvMessage` 缺失 → 记 failed，
并把日志里 `点击了关闭公告按钮` 附近的行一并附上。

---

## TEST-003 —— 核对生效：没发出去不会报成功

**目的**：证明 AC-003 —— 写完之后会回抽屉核对文案；核对不过时不报成功（改报失败）。

**步骤**
1. 复用 TEST-001 的 `S` 与注入时刻 `T0`。
2. 在 `T0` 之后的日志里检索三样东西：
   - `Notice was not published`（核对没过的告警）—— **期望 0 次**；
   - `成功设置notice: 验收公告 1648`（写成功的标记）—— 期望 ≥1 次（与 TEST-001 同一次写入）；
   - `Failed to set notice` —— 若出现，必须是**核对不通过**导致的失败，且同一时刻日志里
     必须有 `Notice was not published`；否则记 failed。
3. 记录 `Failed to set notice` 与 `Notice was not published` 各自的条数。

**期望**：`Notice was not published` = 0；`成功设置notice` ≥ 1；两者不矛盾。

**证据**：三样东西的条数与各自的原文行（带时间戳）。

**人工复核**：日志里 grep `Notice was not published`。

**失败处理**：`Notice was not published` > 0（写了却没发出去）→ 记 failed，并记录抽屉里读到的
文案与期望文案（说明差在哪）；日志说成功但抽屉里是旧文案 → 记 failed。

---

## TEST-004 —— 告警风暴根除

**目的**：证明 AC-004 —— 观察窗口内不再每 15 分钟刷一条公告失败告警。

**步骤**
1. 取 `T0` 之后到观察窗口结束的整段日志（最长 12 分钟）。
2. 按消息归一化计数：
   - `Failed to set notice` → 0 次；
   - `Close notice not found` → 0 次；
   - `Failed to find customize notice button` / `Failed to find edit notice entry` → 各 0 次；
   - 同一类 warning 不出现 ≥3 次。

**期望**：以上全部为 0。

**证据**：窗口起止时刻；各类消息的条数（0）；窗口内 `[I]/[W]/[E]` 各自计数。

**人工复核**：日志里 grep `Failed to set notice` 与 `Close notice not found`。

**失败处理**：出现同类 warning ≥3 次 → 记 failed，列出该类归一化消息与时间戳。

---

## 汇总要求

每项都要给出终态（passed / failed / blocked / skipped_force_majeure）与证据；证据里必须带
取数时刻与原文。最后给出总结论：**全部必需项 passed 才算通过**。
