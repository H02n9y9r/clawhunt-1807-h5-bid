# 求职者 H5 与合成接口 mock

React 18 移动H5，配套Python 3.12/FastAPI、PostgreSQL 16和Valkey 7.2。全部站点、政策、电话与报名资料都是合成示例；不连接真实招聘、模型、短信、地图或客服，不作录用决定。

已覆盖告知同意、7项报名、政策卡、站点与预约、信息自助、撤回清理及断网恢复。源码与测试可以审阅，历史结果和未完成验证见RESULT.md。PSF许可例外仍未获得买方接受，不声称全部许可条款或实机验收已经通过。

## 启动

前提：Docker Engine与Compose可用，5187端口空闲。在本目录运行：

    docker compose up --build -d --wait

打开 http://127.0.0.1:5187/?source_channel=poster_demo 。OpenAPI位于/openapi.json。只绑定本机；数据库及缓存不开放宿主端口。停止服务用docker compose stop，不删除数据卷来模拟持久化通过。

## 复验

主机需要Node 22+、Python 3.12、Microsoft Edge和Docker。下载依赖会访问对应官方包仓库。

    npm ci --ignore-scripts --no-audit --no-fund --cache .cache/npm
    node --use-env-proxy scripts/bootstrap-python.mjs "你的Python3.12解释器路径"
    npm test

npm test运行Compose、HTTP契约、持久化、流程E2E和依赖库存。许可库存生成不代表白名单合格：单独运行node scripts/licenses.mjs --strict会因已知typing_extensions 4.12.2 PSF-2.0例外退出2。真实记录见evidence/license-gate.json。

浏览器测试使用无头Edge、持久隔离profile、GPU/ANGLE、DOM事件和页面CDP截图。evidence下附36张历史截图，来自初交基线；E05修复未重造截图。桌面150%文字及模拟4G不代替真实手机、系统字号、真实4G或语音成功路径。

## 接口、来源及边界

CONTRACT.md区分共用核心契约与本地mock扩展，SOURCES.md列出依赖固定版本和实际采用范围。自编部分沿用LICENSE中的MIT；全部第三方原许可保留在THIRD_PARTY_NOTICES.md和licenses/，不由本项目MIT覆盖。

合成演示密码和签名值明确为synthetic-demo-only等，不可用于生产。没有生产密钥或真实个人资料。未包括可选Taro小程序、认证上架、生产部署及真实任务1/3/5联调。

本次只整理独立说明、证据公开副本及文件清单，没有修改业务实现或重跑全部产品测试。文件清单见evidence/artifact-manifest.json。
