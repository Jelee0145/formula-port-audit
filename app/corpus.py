"""Version-locked public sources. No user files, no code execution."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
import math
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "corpus/manifest.json").read_text(encoding="utf8"))
CACHE = ROOT / ".corpus"


def verify(s, data):
    if sha256(data).hexdigest() != s["sha256"]:
        raise ValueError("Hash mismatch for " + s["path"])
    lines = data.decode("utf8").splitlines()
    for p in s["parts"]:
        assert_excerpt = "\n".join(lines[p["first"] - 1:p["last"]])
        if p["text"] != assert_excerpt:
            raise ValueError("Excerpt mismatch for " + s["path"])
    return lines


def fetch():
    CACHE.mkdir(exist_ok=True)
    for s in SOURCES:
        dest = CACHE / s["source_id"]
        if not dest.exists():
            url = "https://raw.githubusercontent.com/{repository}/{version}/{path}".format(**s)
            data = subprocess.check_output(["curl", "-fsSL", "--max-time", "60", "--proto", "=https", url])
            verify(s, data)
            dest.write_bytes(data)
        verify(s, dest.read_bytes())
        print(s["sha256"][:12], s["path"])


def paragraphs(source, expanded):
    if not expanded:
        yield from source["parts"]
        return
    lines = verify(source, (CACHE / source["source_id"]).read_bytes())
    # Keep excerpt boundaries identical across packs. Other lines are also included.
    here = 1
    for frag in source["parts"] + [{"first": len(lines)+1}]:
        while here < frag["first"]:
            end = min(here + 20, frag["first"] - 1)
            yield dict(first=here, last=end, text="\n".join(lines[here-1:end]))
            here = end + 1
        if "last" in frag:
            yield frag
            here = frag["last"] + 1


def pack(scope):
    if scope not in {"compact", "expanded"}:
        raise ValueError("FPA_CORPUS must be compact or expanded")
    items = {}
    for s in SOURCES:
        for p in paragraphs(s, scope == "expanded"):
            sid = s["source_id"]
            a, b = p["first"], p["last"]
            key = f"{sid}:{a}"
            items[key] = dict(**p, source_id=sid, anchor=key, title=s["title"],
                              url=f'{s["url"]}#L{a}-L{b}', version=s["version"], position=len(items))
    return items


def tokens(text):
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower())


def rank(items, query):
    """Okapi BM25 with title expansion and stable ties."""
    freq = {k: Counter(tokens(x["title"] + " " + x["text"])) for k, x in items.items()}
    df = Counter(t for d in freq.values() for t in d)
    count = len(items)
    avg = sum(sum(d.values()) for d in freq.values()) / count
    terms = sorted(set(tokens(query)))
    def score(k):
        d = freq[k]
        norm = 1.2 * (0.25 + 0.75 * sum(d.values()) / avg)
        return sum(math.log(1 + (count - df[t] + .5) / (df[t] + .5)) *
                   (d[t] * 2.2) / (d[t] + norm) for t in terms if t in d)
    return sorted(items, key=score, reverse=True)


def lines(items):
    return "\n".join(f"[{k}] {p['title']}\n{p['text']}" for k, p in items.items())


CONTRACT_SETS = {
    "binding": ("release", "layout", "policy"),
    "version": ("build", "profiles", "patches", "units"),
}
CASE_SETS = {"M08": "binding", "M09": "binding", "M10": "version", "M11": "version"}


def contracts(group):
    """First-party fixtures, never fetched from a third party."""
    for name in CONTRACT_SETS[group]:
        data = (ROOT / "corpus/contracts" / (name + ".md")).read_bytes()
        rows = data.decode("utf8").splitlines()
        yield dict(source_id=name, title=rows[0][2:], version="v1", rows=rows,
                   sha256=sha256(data).hexdigest())


def case_pack(cid, items):
    if cid not in CASE_SETS:
        return items
    result = items.copy()
    for doc in contracts(CASE_SETS[cid]):
        sid = doc["source_id"]
        for n, text in enumerate(doc["rows"][1:], 2):
            key = f"{sid}:{n}"
            result[key] = dict(source_id=sid, title=doc["title"], version=doc["version"],
                               first=n, last=n, text=text, anchor=key,
                               position=len(result), url=f"#{sid}-L{n}")
    return result


if __name__ == "__main__":
    fetch()
    print(f"{len(pack('expanded'))} passages. Use FPA_CORPUS=expanded to opt in.")
