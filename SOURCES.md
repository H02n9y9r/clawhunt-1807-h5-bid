# 来源、版本与逐文件记录

使用git ls-remote、固定提交的原始文件和官方包元数据核对来源。未克隆或运行参考项目脚本；复用移动组件和标准框架，招聘流程独立实现。

| 上游与许可 | 采用版本/commit | 实际采用及针对性改进 |
|---|---|---|
| ant-design/ant-design-mobile，MIT | 5.42.3 / 8600d5f6aa993492c615e6089b3725c28b76ff85 | 依赖复用Button/Checkbox/ProgressBar/Toast；自写同意、对话、政策、站点预约、自助、离线恢复和150%布局；无源码文件复制 |
| facebook/react，MIT | react/react-dom 18.3.1 / a87edf62d7d69705ddbcec9a24f0780b3db7535f | 使用hooks和DOM，业务状态/REST自写 |
| evanw/esbuild，MIT | 0.24.2 / 745abd9f0c06f73ca40fbe198546a9bc36c23b81 | 构建JSX/CSS、保留linked许可注释；Vite试装发现内置ISC/CC0后移出最终锁文件，废弃原型文件按精确预演/移动核对后删除 |
| microsoft/playwright，Apache-2.0 | 1.58.2 / ce480a952553175eae75342aad2c5e86cdf2cbba | 无头Edge、持久profile、DOM/CDP/网络模拟；不下载浏览器、不用有头UI |
| fastapi/full-stack-fastapi-template，MIT | 72214c573fb2cdf3d234382ca0a0890c00b8234c | 仅参考前后端/OpenAPI/健康依赖组织，未复制实现；上游3.14/PG18不符合本单，重建为3.12/PG16，无Traefik/Adminer |
| assistant-ui/assistant-ui，MIT | 0fa7d04d045cb77f9b7dfb79e53a35a4757d7e06 | 只比较外部消息状态思路，不安装不复制，无额外云runtime |

上述npm包gitHead已读官方registry核对。licenses/中的三份原始MIT正文来自表内固定commit，保留原copyright，不替代各传递包声明。锁文件含精确版本及npm完整性；Pythonwheel摘要/许可在evidence/dependency-licenses.json。

## 逐文件记录

| 文件 | 来源与修改范围 |
|---|---|
| src/main.jsx | 本任务新写React业务，只import上述控件API，无实质上游片段复制 |
| src/style.css | 本任务新写响应式样式，仅import组件全局CSS；rem及弹性布局 |
| backend/app.py | 新写FastAPI mock、持久化、鉴权、合成数据、预约/权利/outbox，未复制模板代码 |
| backend/run.py | 新写仓内缓存启动器 |
| package.json | 本任务选择兼容固定版本，不含Vite |
| package-lock.json | npm实际解析锁，含异平台可选包，不表示全安装 |
| requirements.lock | 本任务固定19项Python包，兼容3.12，PSF缺口明确保留 |
| Dockerfile、compose.yaml | 本任务重写，参考健康依赖组织，按订单环境固定tag+digest |
| .gitignore、.dockerignore、.gitattributes | 新写，排除数据/缓存/profile/依赖/截图二进制，固定源码换行；上游许可正文与导出OpenAPI按原始字节保留 |
| scripts/build.mjs | 新写esbuild构建及dist入口生成，保留法律注释 |
| scripts/serve.mjs | 新写开发静态服务/同源代理；Compose由FastAPI服务 |
| scripts/bootstrap-python.mjs | 新写PyPIwheel下载、SHA256检查、仓内解压，不改系统pip |
| scripts/cleanup-profile.mjs | 新写精确树验证、预演、移动、核对及逐文件清理 |
| scripts/licenses.mjs | 新写许可/版权库存，保留异常项 |
| scripts/persistence.mjs | 新写重启web与db复验，结束清理本次合成会话 |
| scripts/verify.mjs | 新写本交付一条命令精准复验 |
| tests/test_api.py | 初交6项HTTP契约，本次扩展1项E05先自助填写后继续报名的精准回归 |
| tests/e05.mjs | 本次新写E05最小无头Edge/DOM回归，无截图或重型全套 |
| tests/e2e.mjs | 新写DOM E2E、量化/CDP截图、离线/性能，无实机冒充 |
| openapi.json | 从真实运行服务导出，核心与mock扩展在CONTRACT区分 |
| THIRD_PARTY_NOTICES.md | 从实际安装包许可正文机械汇总，保留原版权，不是重新许可 |
| licenses/*.txt | 固定commit上游许可原文，未改正文 |
| evidence/dependency-licenses.json | 锁定包、摘要/许可库存，strict_license_gate=false |
| evidence/license-gate.json | 实际严格许可命令的原生退出码2，未通过项明确保留 |
| evidence/e05-api.json、e05-ui.json | 本次E05精准测试真实输出，无token；初交截图/性能证据不重造 |
| evidence/artifact-manifest.json | 本地源码/证据字节摘要及36张忽略入库截图的摘要；排除manifest自身 |
| evidence/e2e-results.json、persistence.json、verification.json | 本任务真实命令/指标，不含token或真实个人信息 |
| README.md、CONTRACT.md、RESULT.md、SOURCES.md | 本任务中文说明，未复制完整原始订单 |
| LICENSE | 自编部分MIT，不覆盖第三方内容 |

图片/图形由本任务CSS和文字构造，字体用系统字体，没有外部图片、商标、音乐、字体下载。所有数据显式合成，不冒充真实企业来源。

## 许可未通过项

库存89项（含异平台可选项）：70项npm元数据许可为MIT/Apache-2.0/BSD系列；19项Python里typing_extensions 4.12.2为PSF-2.0，超订单字面白名单，其余见机器清单。scramp为MIT-0、tslib为0BSD，均按原文保留，未改写成另一种许可。

PSF是固定Python/FastAPI生态的合同解释冲突，已明确列出；不伪造全部许可通过，不为消除解释器许可重写语言或反复换版本。Python解释器有PSF等许可；官方容器OS有各自系统组件及GPL等许可，与应用包/构建工具分栏，不拿根MIT覆盖。容器系统包尚未完成逐包法律符合性判定，适用范围须合同澄清。当前不声称该许可例外已获买方接受。
