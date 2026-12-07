# 业余无线电俱乐部的接收日志呼号的操作演示

在工程根目录对新库运行 `python3 -m service --db state/demo.sqlite3 demo`。输出逐步列出结构化响应。使用 `python3 -m service actions` 获取其余操作，`resolve-callcode` 是一个可单独调用的业务入口。按下表准备前置状态后，再执行该动作。

| 步骤 | 动作 | 核对字段或状态 |
| --- | --- | --- |
| 1 | `prepare-callbook` | `accepted`、`rejected` |
| 2 | `review-quarantine` | `next_after_ordinal` |
| 3 | `activate-callbook` | `revision`、`epoch` |
| 4 | `resolve-callcode` | `outcome`、`match_ids` |
| 5 | `issue-call-sign-slip` | `outcome`、`revision`、`match_ids` |
| 6 | `post-notice` | `notice_epoch` |
| 7 | `resolve-callcode` | `outcome`、`match_ids` |
| 8 | `close-notice` | `notice_epoch` |
| 9 | `prepare-callbook` | `accepted`、`rejected` |
| 10 | `activate-callbook` | HTTP 409 |
| 11 | `activate-callbook` | `revision`、`epoch` |
| 12 | `resolve-callcode` | `outcome`、`match_ids` |
| 13 | `list-callcode-collisions` | `alias_collisions` |
| 14 | `restore-callbook` | `epoch` |
| 15 | `resolve-callcode` | `outcome`、`match_ids`、`notice_epoch` |
