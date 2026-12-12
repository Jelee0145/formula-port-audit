# Formula Port Audit · 公式移植审计

Does the port preserve the math? A local, source-grounded audit of silent changes when porting textbook formulas to code. SubQ Savant reads a versioned corpus in **one request** or audits the same task after **iterative retrieval**. Deterministic Python checks are independent of the model.

**v0.1 · 技术原型。** 默认内置人工样例，不消耗额度。没有 API Key 就不会请求模型；不把预置样例、接口 mock 或数学模拟当实测，也未证明长上下文胜过检索。适用于本机，不要直接部署到公网。

- [立项计划书](docs/PROJECT_PLAN.md) · [资料清单与固定版本](corpus/manifest.json) · [评估方法](eval/README.md)
- 本地复现：切换左侧案例，查看标题下的任务与伪代码，点引文核对原始行号，点「运行反例」。M01 的源实现输出 5.1897，直接搬用的版本为 −2，修正后回到 5.1897。
- M01 布尔注意力掩码；M02 分类损失；M03 padding 分母；M04 等价缩放（负例）；M05 三项组合。测试复现的是题设中的数学操作，不执行模型输出，不等于运行 PyTorch。
- Cases M01–M05 cover bool masks, loss input conventions, padding reduction, an equivalent scale refactor, and a mixed training path. Open any evidence anchor to inspect the exact upstream lines.

## Local setup · 本地启动

Python 3.12。终端在仓库根目录，先用独立虚拟环境。无需安装浏览器插件或其他服务。

~~~sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8574
~~~

打开 http://127.0.0.1:8574/ 。Windows 若不方便激活，也可以用 .\.venv\Scripts\python.exe 替代下文中的 python。
导出不联网的内置样例回放：`python -m app.export demo.html`（使用 compact 模式）。回放只读，显示导出时跑出的数学结果；在线引用需要访问 GitHub。

## Run a real audit · 模型实测

仅在自己的终端配置 `SUBQ_API_KEY` 环境变量，重启服务。服务不会自动读取 .env，浏览器也没有密钥输入框。密钥只用于向固定的 [SubQ Responses API](https://docs.subq.ai/endpoints/responses-api/) 发请求；无回显、无模型输出代码执行、无自动重试。不要把密钥写进仓库、截图、浏览器或命令历史。

1. 默认 compact 是 15 段经过选择的演示资料。更有意义的实验先执行 `python -m app.corpus`（需 curl），校验 6 个文件的 SHA256 与所有摘录后写入忽略目录 .corpus/。再设环境变量 `FPA_CORPUS=expanded` 并重启。PowerShell 用 `$env:FPA_CORPUS='expanded'`；Linux 用 `export FPA_CORPUS=expanded`。扩展包包含三章教材、三个实现模块的全部行，不是四本完整教材。语料 577 段，原文件共 468,307 字节；字节数不是 token 数。
2. 选择案例与「全量」或「检索」，点「开始审计」。这会将固定样题和相应公开资料传给 SubQ，可能产生费用。Responses 接口可能按服务商策略保留输入。无自定义文件上传。不要同时运行多个服务实例。
3. 全量单次读取当前整个语料，并使用结构化输出返回发现；检索模式用同一个 subq-savant-1.4 模型，BM25 初筛后再执行两次模型补查和一次最终审计。两种方式的题面、终审提示和输出约束相同。算法见 [app/audit.py](app/audit.py)。
4. 同题分别完成两种审计，页面会对照已核验的出处、变更项计数、耗时、输入量；可分别下载 JSON 报告。同一次浏览会话内缓存最近一次报告，刷新页面即清空。失败不会回退到假结果。实测数据以返回的 usage 为准；未知字段不会当作零。要评定真伪仍需人工核验语义。

## Checks · 验证

~~~sh
python -m unittest discover -s tests -v
# Optional: start a local service without a key, in a second terminal:
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
~~~

无扩展语料会跳过完整性测试。浏览器脚本可用 FPA_CHROMIUM 指定本地 Chromium 可执行文件。它只在未配置密钥的页面检查五个案例、引文跳转、数值结果、语料对话框及无密钥阻断；不进行真实请求。后端离线契约测试覆盖成功、失效、伪造引文及错误路径。若企业代理不可达，请自行检查本机网络；不要关闭 TLS 校验。

## Attribution · 资料授权

- [Dive into Deep Learning](https://d2l.ai/), Aston Zhang, Zachary C. Lipton, Mu Li, Alexander J. Smola, v1.0.3. [License: CC BY-SA 4.0](docs/LICENSE-D2L-TEXT) applies to text, [sample code license](docs/LICENSE-D2L-CODE) applies to code. Changes: selected line excerpts, whitespace normalized for display. The excerpted text retains its original license.
- PyTorch v2.5.1, copyright the respective contributors. [License and notices](docs/LICENSE-PYTORCH). Source spans, hashes and versions are in [manifest](corpus/manifest.json).
- 原创题面、人工参考分析与模拟程序属于本项目。v0.1 暂未对外发布；不得把本地实验证据描述为主办方验证或比赛成绩。
