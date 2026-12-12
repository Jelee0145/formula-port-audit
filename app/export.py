"""Generate a completely offline replay with only compact, attributed excerpts."""
from pathlib import Path
import json
import sys
from html import escape
from .audit import analyze
from .cases import CASES, check
from .corpus import ROOT
from .main import catalog, items, scope
import asyncio


async def export(path):
    if scope != "compact":
        raise ValueError("Replay export requires compact excerpts")
    data = {"catalog": dict(catalog(), configured=False),
            "samples": {cid:await analyze(cid,"sample",items) for cid in CASES},
            "checks": {cid:check(cid) for cid in CASES}}
    static=ROOT/"static"
    style=(static/"style.css").read_text(encoding="utf8")
    script=(static/"app.js").read_text(encoding="utf8")
    page=(static/"index.html").read_text(encoding="utf8")
    page=page.replace('<link rel="stylesheet" href="/static/style.css">',f'<style>{style}</style>')
    licenses="\n\n".join(p.read_text(encoding="utf8") for p in sorted((ROOT/"docs").glob("LICENSE-*")))
    page=page.replace('<script src="/static/app.js"></script>',
        '<details style="padding:15px"><summary>Third-party licenses</summary><pre>'+escape(licenses)+
        '</pre></details><script>window.FPA_REPLAY='+json.dumps(data,ensure_ascii=False).replace("<","\\u003c")+
        ';\n'+script+'</script>')
    path.write_text(page,encoding="utf8")


if __name__ == "__main__":
    asyncio.run(export(Path(sys.argv[1])))
