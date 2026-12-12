"""Only the task and expressions go to the model. Never expose labels in prompts."""
import math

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
}

# Human-authored guide for the offline walkthrough; references checked against the loaded corpus.
GUIDE = {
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
    raise KeyError(cid)


def check(cid):
    inputs, labels, src, dst, repair = observed(cid)
    delta = max(abs(a-b) for a,b in zip(src,dst,strict=True))
    residual = max(abs(a-b) for a,b in zip(src,repair,strict=True)) if repair is not None else None
    return dict(case_id=cid, engine="Python · float64 数学模拟（非 PyTorch 实测）",
                inputs=inputs, labels=labels, source=src, target=dst, repaired=repair,
                delta=delta, residual=residual, tolerance=1e-10)
