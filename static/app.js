"use strict";
const $ = id => document.getElementById(id);
const safe = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const verdicts = {changed:"会改变行为",equivalent:"等价改写",insufficient:"证据不足"};
const offline = window.FPA_REPLAY;
const historyByCase = new Map();
let catalog, cid="M01", mode="sample", busy=false;
function text(id, str) { $(id).textContent = str; }
const numeric = n => n==null ? "缺失" : Math.abs(n)<1e-11 ? "0" : n.toFixed(4);
const stat = n => n == null ? "未知" : n.toLocaleString();
function hint(msg, err=false) {
  $("hint").classList.toggle("error",err);
  text("hint", msg);
}
async function get(url, params) {
  const response = await fetch(url,params);
  const body = await response.json();
  if (!response.ok) throw Error(typeof body.detail === "string" ? body.detail : "请求未成功。");
  return body;
}
function refresh() {
  document.querySelectorAll("nav button").forEach(b=>{
    b.setAttribute("aria-pressed",b.dataset.id===cid);
    b.disabled=busy;
  });
  document.querySelectorAll("#modes button").forEach(b=>{
    b.setAttribute("aria-pressed",b.dataset.mode===mode);
    b.disabled=busy;
  });
  $("start").disabled=busy;
  text("start",busy ? "审计中…" : mode==="sample" ? "▶ 查看样例" : "▶ 开始审计");
}
function snippet(s) {
  return s.split("\n").map((l,i)=>`<span><i>${i+1}</i>${safe(l)}</span>`).join("");
}
function locationText(e) { return `${e.title} · L${e.first}–${e.last}`; }
function displayRefs(article,refs) {
  const chips=article.querySelector(".chips"), excerpt=article.querySelector(".excerpt");
  const valid=refs.filter(e=>e.verified);
  const candidates=refs.filter(e=>e.relocated).map(e=>({
    ...e.relocated,quote:e.quote,original:e.anchor
  }));
  if(!refs.length) chips.textContent="未返回证据，不能核对。";
  function choose(e,button) {
    if(e.url.startsWith("#")) excerpt.querySelector("a").onclick=()=>{$("contracts").open=true};
    chips.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed", b===button));
    document.querySelectorAll(".scale i").forEach(i=>i.classList.toggle("active",Number(i.dataset.pos)===e.position));
    excerpt.innerHTML=`<a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer">${safe(locationText(e))} · ${safe(e.version)} ↗</a><pre>${safe(e.quote)}</pre>`;
  }
  [...valid,...candidates].forEach((e,i)=>{
    const button=document.createElement("button");
    button.textContent=e.original?`待复核 · ${e.original} → ${e.anchor}（未计分）`:`[${i+1}] ${locationText(e)}`;
    button.onclick=()=>choose(e,button);
    chips.append(button);
    if(!i) choose(e,button);
  });
  for(const e of refs.filter(x=>!x.verified && !x.relocated)){
    const span=document.createElement("span");
    span.className="invalid";
    span.textContent=`未核验：${e.anchor} · ${e.reason}`;
    chips.append(span);
  }
}
function showContracts(id) {
  const panel=$("contracts");
  const docs=catalog.contracts[catalog.case_sets[id]]||[];
  panel.hidden=!docs.length;
  panel.open=false;
  panel.innerHTML=panel.hidden?"":'<summary>项目自编规格 · 查看本题适用文档</summary>'+
    docs.map(doc=>`<h3>${safe(doc.title)}</h3>`+
      doc.rows.slice(1).map((row,i)=>`<p id="${doc.source_id}-L${i+2}"><b>[${doc.source_id}:${i+2}]</b> ${safe(row)}</p>`).join("")).join("");
  return panel.hidden?0:docs.reduce((n,d)=>n+d.rows.length-1,0);
}
function experimentView(checks,r,report) {
  const ex=r.experiments;
  if(!ex) return;
  const box=document.createElement("section");
  box.className="probe";
  const advice=report.findings.filter(f=>f.recommendation && f.verdict==="changed");
  box.innerHTML=`<h2>验证修复建议</h2>
    <p>${report.mode==="sample"?"内置参考建议":"本次模型建议"} · 请按建议勾选对应操作。未覆盖的方案请保留为未验证。</p>
    ${advice.map(f=>`<p class="tip">${safe(f.recommendation)}</p>`).join("") || "<p>没有可核验的变更建议，可手动探索。</p>"}
    ${ex.options.map(opt=>`<label><input type="checkbox"> ${safe(opt)}</label>`).join("")}
    <div aria-live="polite"></div>`;
  checks.append(box);
  const output=box.querySelector("div");
  const inputs=[...box.querySelectorAll("input")];
  function update() {
    const key=inputs.map(e=>Number(e.checked)).join("");
    const base="0".repeat(inputs.length);
    const trial=ex.trials[key];
    const failures=trial.rows.filter(row=>row.error==null || row.error>r.tolerance);
    const label=key===base?"未验证 · 原移植基线":trial.passed?"所选操作通过全部样本":`所选操作有 ${failures.length} 个反例`;
    output.innerHTML=`<p><strong>${label}</strong> · 共 ${trial.rows.length} 项，绝对容差 1e−10</p>
      <div class="tableScroll"><table><thead><tr><th>输入</th><th>源实现</th><th>原移植</th><th>所选方案</th><th>绝对误差</th></tr></thead>
      <tbody>${trial.rows.map((v,i)=>`<tr><th>${safe(v.label)}</th><td>${numeric(v.source)}</td><td>${numeric(ex.trials[base].rows[i].candidate)}</td><td>${numeric(v.candidate)}</td><td class="${v.error==null || v.error>r.tolerance?"diff":"fixed"}">${numeric(v.error)}</td></tr>`).join("")}</tbody></table></div>
      <p class="note">只验证手动选择的操作组合。通过有限样本不能证明任意输入等价。</p>`;
    if(report.mode!=="sample") report.manual_check={options:ex.options.filter((_,i)=>inputs[i].checked),
      status:key===base?"unverified":trial.passed?"passed":"failed",rows:trial.rows,tolerance:r.tolerance};
  }
  inputs.forEach(input=>{input.checked=!!report.manual_check?.options.includes(input.parentNode.textContent.trim())});
  box.onchange=update;
  update();
}

function table(r) {
  const rows=[["源实现",r.source],["目标",r.target]];
  if(r.repaired) rows.push(["参考修复", r.repaired]);
  return `<div class="check"><strong>${safe(r.inputs)}</strong></div><div class="tableScroll">
    <table><thead><tr><th>实现</th>${r.labels.map(x=>"<th>"+safe(x)+"</th>").join("")}</tr></thead><tbody>
    ${rows.map(([title,row],index)=>`<tr><th>${title}</th>${row.map((n,j)=>`<td class="${Math.abs(n-r.source[j])>r.tolerance?"diff":index===2?"fixed":""}">${numeric(n)}</td>`).join("")}</tr>`).join("")}
    </tbody></table></div><p class="check">最大绝对差 <b>${numeric(r.delta)}</b> ${r.residual===null?" · 对照例，无需修正":" · 参考修复误差 <strong>"+numeric(r.residual)+"</strong>"} </p>
    <div class="note">${safe(r.engine)} · ${offline?"已保存的运行结果":"本地预写测试"}，不执行模型代码。数值按 4 位小数展示。</div>`;
}
function comparison(){
  const lhs=historyByCase.get(cid+":full"),rhs=historyByCase.get(cid+":retrieval");
  $("compare").replaceChildren();
  if (!lhs||!rhs||lhs.corpus_hash!==rhs.corpus_hash) return;
  const refs=r=> new Set(r.findings.flatMap(f=>f.evidence.filter(e=>e.verified).map(e=>e.anchor)));
  const left=refs(lhs),right=refs(rhs);
  const only=(a,b)=>[...a].filter(x=>!b.has(x)).join("、")||"无";
  $("compare").innerHTML=`<article><h2>同题双路对照</h2>
   <p>仅全量引用：${safe(only(left,right))}<br>仅检索引用：${safe(only(right,left))}</p>
   <div class="tableScroll"><table><thead><tr><th>模式</th><th>变更项</th><th>引文段落</th><th>总输入</th><th>耗时 / s</th></tr></thead><tbody>
   ${[lhs,rhs].map((r,i)=>`<tr><th>${i?"检索":"全量"}</th><td>${r.findings.filter(f=>f.verdict==="changed").length}</td><td>${r.metrics.evidence}</td><td>${stat(r.metrics.input)}</td><td>${(r.metrics.ms/1000).toFixed(2)}</td></tr>`).join("")}
   </tbody></table></div><p class="note">只核对原文是否存在，不代表语义判定正确。找到更多证据不一定更好。</p></article>`;
}
function show(report) {
  const out=$("result"), m=report.metrics;
  const markers=new Set(report.findings.flatMap(f=>f.evidence.filter(e=>e.verified).map(e=>e.position)));
  const live=report.mode!=="sample";
  hint(live?`Savant 1.4 实测 · ${m.rounds.length} 次调用 · ${m.relocated||0} 个重定位段待复核 · ${m.passages_seen} 段入模 · 输入 ${stat(m.input)} / 缓存 ${stat(m.cached)} / 非推理输出 ${stat(m.answer)} tokens · ${(m.ms/1000).toFixed(2)} s` :
     `内置样例 · 人工标注，未调用 Savant。${offline?"离线回放":catalog.configured?"服务端已配置密钥":"未配置密钥"}。`);
  out.innerHTML=`<div class="band"><b>证据分布</b><div class="scale" title="按语料段落序号定位，非 token 坐标">${[...markers].map(x=>`<i data-pos="${x}" style="left:${(x+.5)/m.passages_total*100}%"></i>`).join("")}</div><small>${m.evidence} / ${m.passages_total} 段 · ${catalog.scope==="compact"?"精选":"扩展"}</small></div>`;
  if(live) {
    const d=document.createElement("details");
    d.innerHTML=`<summary>每轮用量与下载</summary>${m.rounds.map((r,i)=>`<p>${i+1}. ${r.purpose==="lookup"?"补查":"审计"} · ${r.passages} 段 · 输入 ${stat(r.input)} / 非推理输出 ${stat(r.answer)} · 推理 ${stat(r.reasoning)} · 含推理输出 ${stat(r.output)} tokens · ${r.ms} ms</p>`).join("")}
      <p>${mode==="retrieval"?(m.window_ok===true?"所有输入 ≤ 16k":m.window_ok===false?"超过 16k，不能算短窗口有效样本":"用量未知，无法确认是否在 16k 内"):"单次全量"} · 引文匹配不代表结论正确。</p><button class="light">下载 JSON</button>`;
    d.querySelector("button").onclick=()=>{
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
      a.download=cid+"-"+mode+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500);
    };
    out.append(d);
  }
  for(const [i,f] of report.findings.entries()){
    const art=document.createElement("article");
    art.innerHTML=`<div class="row"><h2>${report.findings.length===1?"审计结果":"发现 0"+(i+1)} <span class="badge ${safe(f.verdict)}">${verdicts[f.verdict]}</span></h2>
      ${i===0?`<button class="light" id="run">▶ ${offline?"回放验证":"运行反例"}</button>`:""}</div>
      ${f.validation_errors ? `<p>该项校验失败，已隔离，不计入发现与引用。 ${safe(f.validation_errors.join("，"))}</p>` : `
      <p><b>${safe(f.trigger)}</b> ${safe(f.impact)}</p>
      <div class="tip">${safe(f.recommendation)}</div>`}
      <div class="chips"></div><div class="excerpt"></div>`;
    out.append(art);
    displayRefs(art,f.evidence);
  }
  const checks=document.createElement("article");
  checks.hidden=true;checks.className="checks";out.prepend(checks);
  $("run").onclick=async()=>{
    const run=$("run"),id=cid;
    run.disabled=true;
    try {
      const r=offline?offline.checks[id]:await get("/api/check/"+id);
      checks.innerHTML=`<div class="row"><h2>${id} 数值验证</h2><button class="light">收起 ↑</button></div>`+table(r);
      experimentView(checks,r,report);
      checks.querySelector("button").onclick=()=>{checks.hidden=true;run.focus()};
      checks.hidden=false;
      checks.scrollIntoView({block:"nearest"});
    }catch(err){hint(err.message,true)}finally{run.disabled=false}
  };
  comparison();
}
async function invoke() {
  if (busy) return;
  if (mode!=="sample" && (offline || !catalog.configured)){
    hint(offline?"这是离线回放。请启动仓库中的 FastAPI 服务，并在服务端设置 SUBQ_API_KEY。":"尚未配置 SUBQ_API_KEY，未发送请求。请在服务端设置密钥并重启，或选择样例。",true);
    return;
  }
  busy=true; refresh();$("result").replaceChildren();
  hint(mode==="sample"?"加载中…":"正在请求 Savant，请保留此页面。失败后不会自动重试。");
  try{
    const data=offline?offline.samples[cid]:await get("/api/audit", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({case_id:cid,mode})});
    historyByCase.set(cid+":"+mode,data);show(data);
  }catch(err){hint("未完成："+err.message,true)}finally{busy=false;refresh()}
}
function select(id,m) {
  if(busy)return;
  cid=id;mode=m;
  const extra=showContracts(cid);
  const c=catalog.cases[cid];
  text("number",cid);text("title",c.title);text("task",c.task);
  $("source").innerHTML=snippet(c.source);$("target").innerHTML=snippet(c.target);
  refresh();$("result").replaceChildren();comparison();
  const r=historyByCase.get(cid+":"+mode);
  if(r){show(r);return}
  if(mode==="sample"){invoke();return}
  hint((mode==="full"?`一次请求发送当前语料全部 ${catalog.passages+extra} 段。`:"BM25 检索、两轮模型补查、一次最终审计。")+
       (offline?" 当前为离线回放，实测需本地服务。":!catalog.configured?" 服务端未配置密钥。":" 启动会向 SubQ 发送参考片段、自编规格及样题，可能消耗额度。"));
}
async function init() {
  catalog=offline?offline.catalog:await get("/api/catalog");
  text("num"," / "+String(Object.keys(catalog.cases).length).padStart(2,"0"));
  text("status",offline?"本地离线回放":catalog.configured?"已配置密钥，未验证":"本地样例 · 免密钥");
  for(const [id,c] of Object.entries(catalog.cases)){
    const b=document.createElement("button");
    b.dataset.id=id;b.innerHTML=`<i>${id.slice(1)}</i><span><b>${safe(c.title)}</b><em>${safe(c.tag)}</em></span>`;
    b.onclick=()=>select(id,mode);document.querySelector("nav").append(b);
  }
  document.querySelectorAll("#modes button").forEach(b=>b.onclick=()=>select(cid,b.dataset.mode));
  $("start").onclick=invoke;
  $("about").onclick=()=>{
    $("infoContent").innerHTML=`<h2>语料与方法</h2><p>${catalog.scope==="compact"?"精选摘录":"完整六文件"} · ${catalog.passages} 段 · ${stat(catalog.characters)} 字符。M08、M09 另含 12 段，M10、M11 另含 17 段自编规格，见题面下方。证据带按段落顺序排列，不是 token 坐标。</p>
    <p>样例由人工标注。全量与检索均使用 ${safe(catalog.model)}；全量一次读入，检索使用 BM25 召回并允许模型补查两轮，每轮正文最多 12,000 UTF-8 字节。16k 输入目标以实际 usage 为准。精选包小，检索也可能看全，不能据此推断长上下文优势。</p>
    <p>点击引文可查看带行号的原文。仅核实文字是否出现，不能保证推论成立。数值验证使用维护者预写的 Python 反例，不执行模型生成代码。</p>
    <ul>${catalog.sources.map(s=>`<li><a href="${safe(s.url)}" target="_blank" rel="noopener noreferrer">${safe(s.title)} · ${s.version} ↗</a><br>${safe(s.license)} · SHA256 ${s.sha256.slice(0,12)}…</li>`).join("")}</ul>
    <p class="note">Dive into Deep Learning · Zhang, Lipton, Li & Smola · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>，示例代码另计。PyTorch 版权归各贡献者。摘录仅规范空白，许可见项目 docs。</p>`;
    $("info").showModal();
  };
  select(cid,mode);
}
init().catch(e=>hint("无法加载："+e.message,true));
