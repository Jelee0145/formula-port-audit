"""Closed numerical experiments. No model text is interpreted as code."""
import math
from itertools import product


def classification(axis, weighted):
    for name, z, y in [
        ("原题", [[3, 0], [2, 1]], [1, 0]),
        ("反向排列", [[-2, 1], [3, 2]], [0, 1]),
        ("等分数对照", [[0, 0], [0, 0]], [1, 0]),
    ]:
        w = [1, 3]
        # Reference: gather each token's probability on the last axis.
        ref = sum(-w[t]*math.log(math.exp(row[t])/sum(map(math.exp, row)))
                  for row, t in zip(z, y)) / sum(w[t] for t in y)
        # Both permutation matrices are symmetric, so transpose preserves y.
        rows = z if axis else zip(*z)
        terms = [w[t]*(math.log(sum(map(math.exp, row))) - row[t])
                 for row, t in zip(rows, y)]
        yield name, ref, sum(terms)/(sum(w[t] for t in y) if weighted else len(y))


def decoding(suffix, bounded):
    for name, size, length in [
        ("方阵短序列", 2, 2), ("只隔离对齐", 3, 1),
        ("只隔离窗口", 5, 5), ("长缓存", 6, 2),
    ]:
        # q=1, d=1. The storage base is deliberately nonzero.
        keys = [j/4 for j in range(size)]
        values = [2, -3, 7, 1, -5, 4][:size]
        for i in range(length):
            pos = 17 + size - length + i
            refs = [j for j in range(size) if 0 <= pos-(17+j) <= 2]
            ref = sum(math.exp(keys[j])*values[j] for j in refs)/sum(math.exp(keys[j]) for j in refs)
            end = (size-length if suffix else 0) + i + 1
            start = max(0, end-3) if bounded else 0
            weights = [math.exp(k-keys[end-1]) for k in keys[start:end]]
            got = sum(a*b for a,b in zip(weights, values[start:end]))/sum(weights)
            yield f"{name} · q{i}", ref, got


def distillation(probability, macro):
    for name, lengths in [("等长", [1,1]), ("长短混合", [1,3]), ("单序列", [3])]:
        costs = []
        means = []
        ref = 0
        for i, length in enumerate(lengths):
            start = len(costs)
            for j in range(length):
                p = .8 if i == 0 else .3
                q = .2 + .05*j
                ref += (p*math.log(p/q)+(1-p)*math.log((1-p)/(1-q)))/length
                pair = [(p, q), (1-p, 1-q)]
                costs.append(sum(t*(math.log(t)-math.log(s)) if probability
                                 else math.exp(t)*(t-math.log(s)) for t,s in pair))
            means.append(sum(costs[start:])/length)
        got = sum(means)/len(means) if macro else sum(costs)/len(costs)
        yield name, ref/len(lengths), got


def pooling(tail, edge, exception):
    # Hand-computed windows, independent of the target length calculation.
    for label, x, sealed, expected in [
        ("开放偶数", [2, 0, 4, 8], False, [1, 4, 8]),
        ("封口偶数", [2, 0, 4, 8], True, [1, 4]),
        ("开放奇数", [2, 0, 4], False, [1, 2]),
        ("零值对照", [0, 0], False, [0, 0]),
    ]:
        rounding = math.ceil if tail and not (sealed and exception) else math.floor
        count = rounding((len(x)+2-3)/2)+1
        actual = []
        for i in range(count):
            window = x[max(0, 2*i-1):2*i+2]
            padded_width = min(3, len(x)+2-2*i)
            actual.append(sum(window)/(len(window) if edge else padded_width))
        yield label+" · 长度", len(expected), count
        for i, ref in enumerate(expected):
            yield f"{label} · 窗口{i}", ref, actual[i] if i < count else None


def penalty(knee, gain, exception):
    for slot, residual in [(1, .5), (2, -1.5), (1, 2), (1, 3), (0, .5), (0, -3)]:
        delta = 1 if slot == 0 else 4/2
        x = abs(residual)
        # Independent Huber reference vs. a scaled Smooth L1 candidate.
        ref = x*x/2 if x <= delta else delta*(x-delta/2)
        effective = 1 if exception and slot == 0 else 2
        beta = effective if knee else 1
        smooth = x*x/(2*beta) if x < beta else x-beta/2
        yield f"槽{slot} · r={residual}", ref, smooth*(effective if gain else 1)


REGISTRY = {
    "M10": (pooling, "默认向上取整", "分母排除隐式填充，保留实测零值", "封口时改为向下取整"),
    "M11": (penalty, "默认阈值取 2", "乘以设备有效阈值", "槽 0 的阈值与增益均回到 1"),
    "M07": (classification, "按最后一维分类", "除以命中类别权重和"),
    "M08": (decoding, "查询对齐缓存末端", "仅允许当前及前两个键"),
    "M09": (distillation, "按概率读取教师字段", "逐序列平均后等权汇总"),
}


def experiments(cid):
    if cid not in REGISTRY:
        return None
    compute, *options = REGISTRY[cid]
    trials = {}
    for bits in product((0,1), repeat=len(options)):
        rows = [dict(label=label, source=ref, candidate=got, error=None if got is None else abs(ref-got))
                for label,ref,got in compute(*bits)]
        trials["".join(map(str, bits))] = dict(rows=rows, passed=all(r["error"] is not None and r["error"] <= 1e-10 for r in rows))
    return dict(options=options, trials=trials)
