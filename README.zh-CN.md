[English](README.md) · **简体中文**

# Formula Port Audit · 公式移植审计

Does the port preserve the math? A local, source-grounded audit of silent changes when porting textbook formulas to code. SubQ Savant reads a versioned corpus in **one request** or audits the same task after **iterative retrieval**. Deterministic Python checks are independent of the model.

**v0.1 · 本地技术原型**　代码能跑，公式还等价吗？从 11 道迁移题中选择一题，检查原文行号，再用独立的数值反例验证修改是否有效。内置样例无需密钥。请仅在本机运行。

[快速启动](#quick-start) · [实验报告](eval/RESULTS.zh-CN.md) · [脱敏数据](eval/results.csv) · [评分方法](eval/README.zh-CN.md) · [资料版本](corpus/manifest.json)

应用和离线演示默认显示英文。点击页眉的「中文」即可切换，保留当前题目和模式。实测报告按语言分别缓存，切换语言不会发起付费调用。查看[中文规格对照](docs/CONTRACTS.zh-CN.md)和[立项计划](docs/PROJECT_PLAN.zh-CN.md)。

## M11 · 哪份配置决定了阈值？

Gauge 5.1 的物理容差是 4 毫米，传感器每个单位表示 2 毫米。普通槽的阈值和增益均为 2，参考槽 0 例外，二者保持为 1。

| M11 单轮对照 | 全量 | 迭代检索 |
|---|---:|---:|
| 终审可见段落 | 594 | 15 |
| 明确确认差异 | 2/2 | 0/2 |
| 排除推理的 token | 132,786 | 5,950 |
| 用时（秒） | 174.45 | 206.86 |

检索方案提出了正确的条件性修复，但未确认配置是否生效。全量报告确认了继承关系。两者在采用正确分支后都通过 6 项数值检查。

## M07 · 试着同时修复两项错误

- **M07 · 改错一半，误差反而更大。** 两种方式都发现了加权分母变化，却漏掉类别轴错位。点击「运行反例」，仅勾选分母修复，损失从 2.6265 变成 1.3133。仅修正分类轴时为 4.7295。**同时修复两项后，损失恢复到参考值 2.3648，全部三项检查通过。**


在 M05–M11 的开发实测中，全量确认 14/15 项差异，迭代检索确认 12/15。差距全部来自 M11。题目自编、样本有限、包含补测，尚不能推出普遍优势。数值反例为 Python 数学模拟，未执行模型代码或实际 PyTorch 算子。

<a id="quick-start"></a>

## Local setup · 本地启动

使用 Python 3.12。已在仓库根目录时跳过前两行。无需安装浏览器插件或其他服务。

~~~sh
git clone https://github.com/Jelee0145/formula-port-audit.git
cd formula-port-audit
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8574
~~~

打开 http://127.0.0.1:8574/ 。Windows 若不方便激活，也可以用 .\.venv\Scripts\python.exe 替代下文中的 python。
导出不联网的内置样例回放：`python -m app.export demo.html`（使用 compact 模式）。回放只读，显示导出时跑出的数学结果；在线引用需要访问 GitHub。

## 跨文档案例与修复验证

M08（Cedar-R2 缓存解码）和 M09（Iris-4 教师蒸馏）使用项目原创的虚构接口。题面下展开「项目自编规格」核对 [版本](corpus/contracts/release.md)、[布局](corpus/contracts/layout.md)、[策略](corpus/contracts/policy.md)。同一包里也有其他版本的规则。每题额外加入 12 段，compact 共 34 段，expanded 共 589 段。M01–M07 的 expanded 仍有 577 段。实测时规格与题面一样会进入模型可用资料。

M10（Wave 3.1 流式汇总）和 M11（Gauge 5.1 残差代价）使用另一组自编版本规格，按 [构建清单](corpus/contracts/build.md)、[配置层级](corpus/contracts/profiles.md)、[补丁与运行时例外](corpus/contracts/patches.md)、[设备单位](corpus/contracts/units.md) 追踪生效值。每题在基础资料上增加 17 段，compact 共 39 段，expanded 共 594 段。规格为虚构教学用例。

引文只在终审可见段落内按连续原文核验。错引若有唯一的长原文匹配，可点「待复核」查看原锚点、候选位置和行号。候选不计入核验数，也不改变证据不足判定。

在 M07–M11 的样例或模型报告中点「运行反例」，查看「验证修复建议」。按报告中实际提出的操作逐项勾选，比较原移植、所选方案和源实现。上方“参考修复”只代表维护者的预设方案。例如 M07 仅勾选除以权重和，即可重现只改分母仍失败。下载实测 JSON 时包含最近一次手动选择和数值结果（manual_check）。不能映射或有歧义时保持未验证。程序不解析或运行模型代码。离线回放也能切换预计算的组合，M07–M09 各四种，M10–M11 各八种。

## Run a real audit · 模型实测

仅在自己的终端配置 `SUBQ_API_KEY` 环境变量，重启服务。服务不会自动读取 .env，浏览器也没有密钥输入框。密钥只用于向固定的 [SubQ Responses API](https://docs.subq.ai/endpoints/responses-api/) 发请求；无回显、无模型输出代码执行、无自动重试。不要把密钥写进仓库、截图、浏览器或命令历史。

1. 默认 compact 是 22 段经过选择的演示资料。更有意义的实验先执行 `python -m app.corpus`（需 curl），校验 6 个文件的 SHA256 与所有摘录后写入忽略目录 .corpus/。再设环境变量 `FPA_CORPUS=expanded` 并重启。PowerShell 用 `$env:FPA_CORPUS='expanded'`；Linux 用 `export FPA_CORPUS=expanded`。扩展包包含三章教材、三个实现模块的全部行，不是四本完整教材。语料 577 段，原文件共 468,307 字节；字节数不是 token 数。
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

无扩展语料会跳过完整性测试。浏览器脚本可用 FPA_CHROMIUM 指定本地 Chromium 可执行文件。它只在未配置密钥的页面检查十一个案例、引文跳转、数值结果、语料对话框及无密钥阻断；不进行真实请求。后端离线契约测试覆盖成功、失效、伪造引文及错误路径。若企业代理不可达，请自行检查本机网络；不要关闭 TLS 校验。

## Attribution · 资料授权

- [Dive into Deep Learning](https://d2l.ai/), Aston Zhang, Zachary C. Lipton, Mu Li, Alexander J. Smola, v1.0.3. [License: CC BY-SA 4.0](docs/LICENSE-D2L-TEXT) applies to text, [sample code license](docs/LICENSE-D2L-CODE) applies to code. Changes: selected line excerpts, whitespace normalized for display. The excerpted text retains its original license.
- PyTorch v2.5.1, copyright the respective contributors. [License and notices](docs/LICENSE-PYTORCH). Source spans, hashes and versions are in [manifest](corpus/manifest.json).
- 本项目原创代码、题面与文档采用 [MIT License](LICENSE)。第三方摘录及其许可证保留原授权。
