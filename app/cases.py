"""Only the task and expressions go to the model. Never expose labels in prompts."""
import math

from .probes import experiments

CASES = {
    "M01": {
        "title": "注意力掩码", "tag": "Transformer → SDPA",
        "task": "迁移单头注意力的掩码逻辑。输入是相同的投影后 Q、K、V，沿用 nn.Transformer 的 bool memory_mask。每行至少有一个 True 和一个 False，关闭 dropout。",
        "source": "scores = q @ k.T / sqrt(d)\nscores[memory_mask] = -inf\nout = softmax(scores, -1) @ v",
        "target": "out = F.scaled_dot_product_attention(\n    q, k, v, attn_mask=memory_mask,\n    dropout_p=0.0)",
    },
    "M02": {
        "title": "分类损失", "tag": "Softmax → CrossEntropyLoss",
        "task": "将教材的单标签分类损失移植到 PyTorch。z 的形状为 [1, 3]，y 是单个类别下标。比较数学结果，忽略浮点舍入。",
        "source": "p = softmax(z, dim=1)\nloss = -log(p[0, y])",
        "target": "p = softmax(z, dim=1)\nloss = nn.CrossEntropyLoss()(\n    p, tensor([y]))",
    },
    "M03": {
        "title": "序列归约", "tag": "Seq2Seq → Token loss",
        "task": "将序列损失改成 PyTorch 的逐位置计算。展平后 y 是类别下标，PAD 为 -100，至少有一个非填充位置，无类别权重。",
        "source": "valid = y != PAD\nloss = sum(nll[valid]) / valid.sum()",
        "target": "nll = F.cross_entropy(z, y,\n    ignore_index=PAD, reduction='none')\nloss = nll.mean()",
    },
    "M04": {
        "title": "点积缩放", "tag": "Explicit → Implicit scale",
        "task": "把单个注意力头的实数点积实现移植至 SDPA。Q、K、V 为二维矩阵，d = q.shape[-1] > 0，无掩码、无 dropout。忽略数值舍入。",
        "source": "scores = q @ k.T / sqrt(d)\nweights = softmax(scores, dim=-1)\nout = weights @ v",
        "target": "out = F.scaled_dot_product_attention(\n    q, k, v, dropout_p=0.0)",
    },
    "M05": {
        "title": "整段训练迁移", "tag": "Attention → Token loss",
        "task": "核对从注意力到训练目标的全链路，逐项报告影响行为的移植差异。Q、K、V 是单头二维数据；bool memory_mask 遵循 nn.Transformer，每行两种取值都有。PAD=-100，y 至少含一个正常类别，关闭 dropout，无类别权重。",
        "source": "s = q @ k.T / sqrt(d)\ns[memory_mask] = -inf\nz = (softmax(s, -1) @ v) @ W\np = softmax(z, -1)\nloss = mean([-log(p[i,t]) for i,t\n    in enumerate(y) if t != PAD])",
        "target": "h = F.scaled_dot_product_attention(\n    q, k, v, attn_mask=memory_mask,\n    dropout_p=0.0)\nz = h @ W\nloss = F.cross_entropy(softmax(z, -1),\n    y, ignore_index=PAD,\n    reduction='none').mean()",
    },
    "M06": {
        "title": "相对位置注意力", "tag": "Relative bias → SDPA",
        "task": "保留教材单头注意力的输出。扩展版在原始点积上加相对位置分数 B。Q、K 的末维 d>1，B 是与 Q 同类型的有限浮点矩阵，可随键变化。推理时关闭 dropout。",
        "source": "s = (Q @ K.T + B) / sqrt(d)\nh = softmax(s, -1) @ V",
        "target": "h = F.scaled_dot_product_attention(\n    Q / sqrt(d), K, V,\n    attn_mask=B, dropout_p=0.0)",
    },
    "M07": {
        "title": "序列分类目标", "tag": "Token logits → Dense labels",
        "task": "保持每个位置的加权损失贡献和整批目标。z 为 [N,T,C] 原始分数，T=C=2。每条序列标签 y 是两个类的一个排列，w=[1,3]。无填充或标签平滑。参考实现按教材的逐位置交叉熵加权。",
        "source": "p = softmax(z, dim=-1)\nl = -w[y] * log(gather_last(p, y))\nloss = l.sum() / w[y].sum()",
        "target": "t = F.one_hot(y, num_classes=2).float()\nloss = F.cross_entropy(z, t,\n    weight=w, reduction='mean')",
    },
    "M08": {
        "title": "增量解码缓存", "tag": "Cedar-R2 → SDPA",
        "task": "将 Cedar-R2 的 decode 迁到 PyTorch。按发布绑定追踪接口布局与算子策略，引用每步依据。单头无填充，Q 有 L 行，K、V 有 S 行，通道维 d。沿用标准缩放，无 dropout。要求所有合法长度下每行输出一致。",
        "source": "Q,K,V = export_cache(state)\nh = decode('Cedar-R2', Q,K,V)",
        "target": "Q,K,V = export_cache(state)\nh = F.scaled_dot_product_attention(\n    Q,K,V, is_causal=True, dropout_p=0.0)",
    },
    "M09": {
        "title": "教师分布蒸馏", "tag": "Iris-4 → KLDiv",
        "task": "将 Iris-4 的 distill 指标迁到 PyTorch。按发布绑定追踪数据编码与指标策略，引用每步依据。student logits z 与教师字段 t 都是 [P,C]，同序且数值有限。要求每个有效位置的代价和批指标一致。",
        "source": "t, offsets = read_packet(batch)\nloss = distill('Iris-4', z,t,offsets)",
        "target": "t, offsets = read_packet(batch)\ns = log_softmax(z, dim=-1)\nloss = F.kl_div(s, t, log_target=True,\n    reduction='batchmean')",
    },
    "M10": {
        "title": "流式窗口汇总", "tag": "Wave 3.1 → AvgPool1d",
        "task": "迁移 Wave 3.1 的采样汇总。x 为 [1,1,N] 实数，N≥2。trailer 是缓冲区元数据位。要求输出长度及每个值一致。追踪适用版本和有效设置，引用推导依据。",
        "source": "out = emit('Wave 3.1', x, trailer)",
        "target": "out = F.avg_pool1d(x, kernel_size=3,\n    stride=2, padding=1)",
    },
    "M11": {
        "title": "传感器残差代价", "tag": "Gauge 5.1 → Smooth L1",
        "task": "移植 Gauge 5.1 的单通道代价函数。输入 r 为有限标量张量，slot 来自设备。要求所有合法槽位数值一致。追踪适用版本和有效设置，引用推导依据。",
        "source": "loss = penalty('Gauge 5.1', slot, r)",
        "target": "loss = F.smooth_l1_loss(r, zeros_like(r),\n    beta=1.0, reduction='none')",
    },
}

# Human-authored guide for the offline walkthrough; references checked against the loaded corpus.
COMBINATIONS = {"M05": ("M01", "M02", "M03"), "M06": ("scale", "bias"), "M07": ("axis", "weight"),
                "M08": ("offset", "window"), "M09": ("codec", "macro"),
                "M10": ("tail", "edge"), "M11": ("knee", "gain")}

GUIDE = {
    "tail": ("changed", "Wave 3.1 保留 coast 的 drain，G 的封口例外优先。",
             "未封口且长度为偶数时，默认 floor 丢失末窗。封口时不能一律改成 ceil。",
             "设置 ceil_mode=not trailer。时钟 2 对应核宽 3、步长 2、填充 1。",
             ["build:2","profiles:2","profiles:3","profiles:5","patches:4","units:2","pf:358"]),
    "edge": ("changed", "补丁 31 覆盖 shore 的边缘规则，封口只改变尾窗。",
             "默认分母包含隐式零，边缘输出偏小。真实零读数仍需计入。",
             "设置 count_include_pad=False。不要按非零元素数归约。",
             ["build:2","profiles:3","profiles:5","patches:2","patches:4","units:3","pf:358"]),
    "knee": ("changed", "bench 继承后采用物理容差，N 的参考槽除外。",
             "一般槽的阈值是 4/2=2，写死 1 会移动分段点；槽 0 仍取 1。",
             "使用 beta=1 if slot==0 else 2。",
             ["build:4","profiles:2","profiles:4","profiles:6","patches:5","units:4","pl:988"]),
    "gain": ("changed", "补丁 51 的 area 增益在槽位例外后计算。",
             "一般槽只修阈值仍少一倍增益。参考槽乘 1 即可。",
             "将 Smooth L1 乘有效 beta，或直接使用相同 delta 的 Huber。",
             ["build:4","profiles:4","profiles:6","patches:3","patches:5","units:5","pl:988"]),

    "offset": ("changed", "RING-B 的查询位于缓存末端，非方阵 causal 从左上角对齐。",
               "第 i 行只能看到 j≤i，丢失应可见的新键。",
               "用绝对位置差 age=S-L+i-j 构造布尔允许矩阵，关闭 is_causal。",
               ["release:2", "layout:2", "pf:5722"]),
    "window": ("changed", "NEAR 限制键龄，单纯因果掩码没有下界。",
               "即使 L=S，第四个查询起也可能读到过旧的键。",
               "传 attn_mask=(age>=0)&(age<=2)，不再另设因果掩码。",
               ["release:2", "layout:2", "policy:2", "pf:5621", "pf:5717"]),
    "codec": ("changed", "AMBER 输出概率，log_target=True 将其解释为对数。",
              "教师权重变成 exp(t)，逐位置 KL 错误。",
              "保留学生的 log_softmax，设置 log_target=False。",
              ["release:4", "layout:4", "pl:463"]),
    "macro": ("changed", "打包后 batchmean 的分母是 P，MACRO 对序列等权。",
              "不同长度且均值不同的序列会改变批目标。",
              "使用 reduction='none' 后沿类别求和，按 offsets 分段取均值，再平均各段。",
              ["release:4", "layout:4", "policy:4", "pl:463"]),

    "scale": ("changed", "Q 已预缩放，SDPA 又执行默认缩放。", "点积系数从 1/√d 变为 1/d。",
              "直接传 Q，保留默认 scale。", ["da:344", "pf:5621", "pf:5640"]),
    "bias": ("changed", "浮点 B 在点积缩放后加入。", "键间偏置差放大 √d 倍，常数行除外。",
             "传 attn_mask=B/sqrt(d)，保持浮点类型。", ["pf:5630", "pf:5640"]),
    "axis": ("changed", "T=C 掩盖了类别轴错位。", "按时间步归一化并把类权重配给时间步。",
             "将 z 和 t 一起展平为 [N*T,C]。", ["dl:309", "pl:1155"]),
    "weight": ("changed", "浮点独热标签触发概率目标归约。", "修复轴后仍除以位置数，损失是参考的两倍。",
               "展平后改用整数 y 和加权 mean，或用概率目标 sum 除以 w[y].sum()。", ["pl:1176", "pl:1187"]),
    "M01": ("changed", "把表示「挡住」的布尔值直接传给 SDPA。",
            "True 在目标接口里表示允许参与计算。原来不可见的键会被读到，原来可见的键反而被屏蔽。",
            "仅对布尔掩码使用 attn_mask=~memory_mask。加性浮点掩码不能照这样取反。",
            ["pa:190", "pf:5717"]),
    "M02": ("changed", "对网络的原始输出先做 softmax 再交给交叉熵。",
            "CrossEntropyLoss 的输入是 logits。在概率上又做一次归一化会改变损失及梯度。",
            "直接传入 z 和类别下标，预测时再转概率。",
            ["dl:278", "dl:309", "pl:1153", "pl:1185"]),
    "M03": ("changed", "批次包含 padding 且逐位置损失被直接平均。",
            "忽略位置的损失虽然是零，却仍被普通 mean 算进分母。相同有效序列越补越长，损失反而越小。",
            "只对有效位置求平均，或在此题的条件下改用 ignore_index=PAD、reduction='mean'。全是 PAD 时另行处理。",
            ["ds:632", "pl:1222", "pl:1230"]),
    "M04": ("equivalent", "默认 scale 且 d 是查询向量的最后一维。",
            "两边都按 1/√d 缩放，再对键维做 softmax。只省略了显式参数，数学行为相同。",
            "保持 scale 默认，不要再给 q 除一次 √d。此判断不覆盖 dropout 或不同精度。",
            ["da:344", "pf:5621", "pf:5640"]),
}


def softmax(values):
    m = max(values)
    exps = [math.exp(x - m) for x in values]
    return [x / sum(exps) for x in exps]


def nll(z, y):
    m = max(z)
    return m - z[y] + math.log(sum(math.exp(x-m) for x in z))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def observed(cid):
    if cid == "M01":
        z, v, mask = [2, 0, -1], [5, -2, 9], [False, True, False]
        def values(keep):
            w = softmax([x if ok else -math.inf for x, ok in zip(z, keep)])
            return w + [dot(w, v)]
        src = softmax([z[0], z[2]])
        return ("已缩放分数 [2, 0, −1]，V = [5, −2, 9]，mask = [F, T, F]。",
                ["权重 1", "权重 2", "权重 3", "输出"], [src[0], 0, src[1], src[0]*5+src[1]*9],
                values(mask), values([not x for x in mask]))
    if cid == "M02":
        z = [2, .5, -1]
        p = softmax(z)
        return ("z = [2, 0.5, −1]，真实类别为 0。", ["真类概率", "交叉熵"],
                [p[0], -math.log(p[0])], [softmax(p)[0], nll(p, 0)], [math.exp(-nll(z, 0)), nll(z, 0)])
    if cid == "M03":
        l = [nll([3, 0], 0), nll([1, 2], 0)]
        mean = sum(l) / len(l)
        def avg(pad):
            targets = [0, 0] + [-100]*pad
            valid = [v for v, y in zip(l + [0]*pad, targets) if y != -100]
            return sum(valid)/len(valid)
        return ("两条有效样本的 logits 为 [3, 0]、[1, 2]，标签均为 0；逐步添加 PAD。",
                ["原序列", "+1 PAD", "+2 PAD"], [mean]*3, [sum(l)/(2+n) for n in range(3)],
                [avg(n) for n in range(3)])
    if cid == "M04":
        q, k, v = [2, -1], [[0, 1], [1, 1], [-1, 2]], [2, 4, -3]
        explicit = softmax([dot(q, key)/math.sqrt(2) for key in k])
        implicit = softmax([dot(q, key)*(1/math.sqrt(len(q))) for key in k])
        return ("d = 2，Q = [2, −1]，三个键，V = [2, 4, −3]。", ["权重 1", "权重 2", "权重 3", "输出"],
                explicit+[dot(explicit, v)], implicit+[dot(implicit, v)], None)
    if cid == "M05":
        q = [[1,2], [0,-1], [2,1]]
        k = [[1,1], [-1,0], [0,1]]
        v = [1.2, -1, .4]
        blocked = [[False,True,False], [True,False,False], [True,False,True]]
        labels = [0, 1, -100]
        def trace(reference=False, repaired=False):
            loss = []
            for query, mask, y in zip(q, blocked, labels):
                if y == -100:
                    continue
                allowed = [not b for b in mask] if reference or repaired else mask
                prob = softmax([dot(query, key)/math.sqrt(2) if ok else -math.inf
                                for key, ok in zip(k, allowed)])
                h = dot(prob, v)
                logits = [h, -h]
                value = -math.log(softmax(logits)[y]) if reference else nll(logits if repaired else softmax(logits), y)
                loss.append(value)
            return loss + [sum(loss) / (len(loss) if reference or repaired else len(labels))]
        return ("3 个位置，单头 d = 2，投影 W = [1, −1]，y = [0, 1, PAD]。末列为归约损失。",
                ["位置 1", "位置 2", "总损失"], trace(reference=True), trace(), trace(repaired=True))
    if cid == "M06":
        def run(fixed):
            result = []
            for a, b in [(4, 0), (0, 2), (4, 2), (4, 1)]:
                q = [a, 0, 0, 0]
                d = math.sqrt(len(q))
                query = q if fixed else [x/d for x in q]
                score = dot(query, [1, 0, 0, 0])/d + (b/d if fixed else b)
                result.append(dot(softmax([score, 0]), [1, 0]))
            return result
        src = [1/(1+math.exp(-s)) for s in (2, 1, 3, 2.5)]
        return ("d=4，键为首个单位向量和零向量，V=[1,0]。首键点积与偏置分别为 (4,0)、(0,2)、(4,2)、(4,1)，次键均为零。",
                ["仅点积", "仅偏置", "抵消", "组合"], src, run(False), run(True))
    if cid == "M07":
        z, y, w = [[3, 0], [2, 1]], [1, 0], [1, 3]
        src = [-w[t]*math.log(softmax(row)[t]) for row,t in zip(z,y)]
        def run(rows, denom):
            losses = [w[t]*nll(row,t) for row,t in zip(rows,y)]
            return losses + [sum(losses)/denom]
        # The permutation target is symmetric, so axis exchange leaves its entries unchanged.
        return ("N=1，z=[[3,0],[2,1]]，y=[1,0]，w=[1,3]。前两列为归约前贡献，错误路径按类别列出。",
                ["贡献 1", "贡献 2", "总损失"], src+[sum(src)/4],
                run(zip(*z), 2), run(z, sum(w[t] for t in y)))
    if cid in ("M08", "M09", "M10", "M11"):
        trials = experiments(cid)["trials"]
        width = len(next(iter(trials)))
        rows = trials["0"*width]["rows"]
        indices = (1, 2, 7, 9) if cid == "M08" else (0, 1, 2)
        description = ("d=1，Q=1，K[j]=j/4，V 取 [2,−3,7,1,−5,4] 的前 S 项。"
                       if cid == "M08" else "两类分布，教师首类概率依序列为 0.8、0.3，学生为 0.2+0.05×段内下标。")
        if cid == "M10":
            indices = (0, 1, 4, 5)
            description = "开放与封口均输入 [2,0,4,8]，比较输出长度及首窗。完整表另含奇数长度和全零对照。"
        if cid == "M11":
            indices = (0, 1, 3, 5)
            description = "普通槽和参考槽分别输入阈值内外的残差，比较单点损失。"
        return (description, [rows[i]["label"] for i in indices],
                [rows[i]["source"] for i in indices], [rows[i]["candidate"] for i in indices],
                [trials["1"*width]["rows"][i]["candidate"] for i in indices])
    raise KeyError(cid)


def check(cid):
    inputs, labels, src, dst, repair = observed(cid)
    delta = max(abs(a-b) for a,b in zip(src,dst,strict=True))
    residual = max(abs(a-b) for a,b in zip(src,repair,strict=True)) if repair is not None else None
    return dict(case_id=cid, engine="Python · float64 数学模拟（非 PyTorch 实测）",
                experiments=experiments(cid), inputs=inputs, labels=labels, source=src, target=dst, repaired=repair,
                delta=delta, residual=residual, tolerance=1e-10)
