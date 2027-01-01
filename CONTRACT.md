# 本地联调合同

REST前缀 /api/v1，JSON；错误统一为code和message两个字段。openapi.json从实际服务导出，另有同源 /openapi.json。订单只给定会话与令牌化的核心路由；其余为本地mock约定，需与任务1/3/5确认。

| 方法与相对路径 | 输入/输出 | 来源 |
|---|---|---|
| POST /agent/sessions | accepted、consent_version、consent_at、source_channel → session_id、session_token | 核心给定；同意字段/令牌为本地扩展 |
| POST /agent/sessions/{id}/messages | text及可选client_message_id → reply、quick_replies、progress{done,total,fields}、actions，另有cards | 核心给定；去重编号/卡片为扩展 |
| POST /vault/tokenize | type/value → token；需X-Session-Id和X-Session-Token，只接受SYNTHETIC:合成值 | 核心给定，mock限制 |
| POST /vault/detokenize | token/reason → 403权限不足 | 核心给定；求职者无员工解密权限 |
| GET /agent/sessions/{id} | candidate、messages、progress、booking、ended_minor | 本地恢复扩展 |
| GET /stations?session_id=… | 距离、在招人数、合成站点及时段 | 本地扩展 |
| POST /sessions/{id}/bookings | station_id、slot_start、request_id → booking | 本地扩展 |
| PATCH /sessions/{id}/bookings/{booking_id} | 同上；取消旧预约并建立新预约 | 本地扩展 |
| DELETE /sessions/{id}/bookings/{booking_id} | 幂等取消 | 本地扩展 |
| GET/PATCH /sessions/{id}/profile | 查看/更正7项，不可改status/同意字段 | 本地扩展 |
| GET /sessions/{id}/export | UTF-8 JSON副本，不导出session_token | 本地扩展 |
| DELETE /sessions/{id} | 删除资料、对话、预约、合成token及关联outbox | 本地扩展 |
| GET /privacy、GET /health | 告知版本、数据库/cache健康、零模型请求 | 本地扩展 |

求职者鉴权用X-Session-Token，不放URL。不勾选不能开始，服务端再次核验true、当前版本及近15分钟带时区时间。渠道只收1～80位字母数字下划线横线。前端记录值与profile服务端确认值已测一致。

7项对应birth_ym、area_text、job_type、has_ebike、start_text、experience_text、health_cert；false也算已回答。只收出生年月和街道，不收证件/门牌。姓名手机为合成token，真实值不进入模型。未成年人触发end_minor停止采集、转人工，不自动作录用决定。show_stations与handoff由消息返回；预约确认由独立mock预约接口完成，恢复会话包含结果。

同消息编号同正文只处理一次，撞不同正文返回409。前端先保存待发内容及编号，重连沿用原编号；进度以服务端字段为准。PostgreSQL事务/行锁、SQLite开发回退IMMEDIATE事务，提交后才返回；这是小型mock，不宣称生产高并发。

自助可先填任意后续字段。报名下一题、答案写入与快捷项均选FIELDS顺序中的第一个缺失值，不能用done当下标；done只表示已填数量。前端用progress.fields寻找首缺字段，已填job_type不会让birth_ym被跳过，false不是缺失。

政策卡含DEMO出处编号、版本、章节、日期及免责声明。站点坐标、距离、虚拟号与时段均合成。语音仅在浏览器支持本地识别时尝试，不支持或失败则回文字，不上传录音；E2E注入识别失败，不宣称真实ASR成功。

事件candidate.created/updated/completed、booking.created/cancelled、handoff.requested与业务同事务写outbox，用标准库HMAC-SHA256对排序UTF-8 JSON签名，头为X-Signature-SHA256。mock不发送Webhook，H5没有签名键。撤回时关联事件删除，成功请求（含健康检查）顺带清理超过30天的合成会话；没有定时后台。Valkey作连通性依赖，不是数据真源。

真实模型、OpenAI兼容适配、脱敏保险箱及员工JWT由其他任务负责，本H5按固定会话合同联调。不向外部模型发送示例内容；不拿mock回复冒充真实Agent引擎运行。
