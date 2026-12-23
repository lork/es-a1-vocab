# -*- coding: utf-8 -*-
"""
v3.2 改造脚本：多单词本架构 + 首页选本路由 + 进度分区 + 三类卡片分支。

变更点：
1. DATA 拆为 DATA_A1 / DATA_MOD1，引入 BOOKS 注册表
2. 进度按书本分区存储：A1 沿用 es_a1_vocab_v1（旧进度不丢），新书用新 key
3. 新增首页（单词本选择），可进可退
4. 卡片按 kind 分支：普通词 / 变位形式（展示所属动词完整变位表）/ 句型结构（结构解析）
5. 删除「✅ 答对了！详解已解锁，现在可以标记「记住」」提示
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "西班牙语A1单词本.html"
BACKUP = pathlib.Path("/tmp/es-v3.1-backup.html")

src = HTML.read_text(encoding="utf-8")
BACKUP.write_text(src, encoding="utf-8")

changes = []


def sub(old, new, count=1, label=""):
    """精确替换，命中数不符直接报错，避免漏改。"""
    global src
    n = src.count(old)
    if n != count:
        raise SystemExit(f"[FAIL] {label or old[:50]!r} 期望命中 {count} 处，实际 {n} 处")
    src = src.replace(old, new)
    changes.append(label or old[:40])


# ══════════════════════════════════════════════════════════
# 1. CSS：首页样式 + 句型结构变体 + 解析块
# ══════════════════════════════════════════════════════════
sub(
    "/* ---------- 视口与卡片 ---------- */",
    """/* ---------- 单词本首页 ---------- */
#home{display:none;flex:1 1 auto;min-height:0;overflow-y:auto;padding:15px 14px 26px;-webkit-overflow-scrolling:touch}
#home.on{display:block}
#track.off{display:none}
.home-hd{text-align:center;margin-bottom:15px}
.home-hd h2{margin:0 0 4px;font-size:19px;font-weight:800;letter-spacing:-.2px}
.home-hd p{margin:0;font-size:12px;color:var(--muted);font-weight:600}
.bk{background:var(--card);border:2px solid var(--card-line);border-radius:var(--radius);overflow:hidden;margin-bottom:12px}
.bk-top{height:7px;border-bottom:2px solid var(--card-line)}
.bk-bd{padding:13px 15px 14px}
.bk-hd{display:flex;align-items:center;gap:8px;margin-bottom:11px;flex-wrap:wrap}
.bk-name{font-size:11.5px;font-weight:800;padding:4px 10px;border-radius:var(--radius-m);border:2px solid var(--card-line);background:var(--brand);color:var(--on-brand);letter-spacing:.3px}
.bk-name.m2{background:var(--tag-pos-bg);color:var(--tag-pos-ink)}
.bk-tag{font-size:11px;font-weight:800;padding:3px 8px;border-radius:var(--radius-m);border:2px solid var(--card-line)}
.bk-tag.doing{background:var(--ok-soft);color:var(--ok)}
.bk-tag.todo{background:var(--disabled-bg);color:var(--disabled-ink);border-color:var(--surface-line)}
.bk-num{margin-left:auto;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums;font-weight:700}
.bk-prog{display:flex;align-items:center;gap:9px;margin-bottom:11px}
.bk-pbar{flex:1 1 auto;height:12px;background:var(--surface-line);border:2px solid var(--card-line);border-radius:3px;overflow:hidden}
.bk-pfill{height:100%;background:var(--gold)}
.bk-pct{flex:0 0 auto;font-size:12px;font-weight:800;min-width:36px;text-align:right;font-variant-numeric:tabular-nums}
.bk-ft{display:flex;align-items:center;justify-content:space-between;gap:10px}
.bk-stat{font-size:11.5px;color:var(--muted);font-weight:600}
.bk-go{background:var(--brand);color:var(--on-brand);border:2px solid var(--card-line);border-radius:var(--radius-m);padding:8px 16px;font-size:13px;font-weight:800;white-space:nowrap}
.bk-go.m2{background:var(--tag-pos-bg)}
.bk-go.ghost{background:var(--ghost-bg);color:var(--ghost-ink)}
.home-note{text-align:center;font-size:11px;color:var(--hint-ink);line-height:1.6;margin-top:14px}

/* ---------- 视口与卡片 ---------- */""",
    1,
    "CSS: 首页样式",
)

sub(
    '.sheet::before{content:"";position:absolute;inset:0 0 auto 0;height:7px;background:var(--brand);border-bottom:2px solid var(--card-line)}',
    '.sheet::before{content:"";position:absolute;inset:0 0 auto 0;height:7px;background:var(--brand);border-bottom:2px solid var(--card-line)}\n'
    ".card.struct .sheet::before{background:var(--tag-pos-bg)}\n"
    ".card.struct .group{background:var(--tag-pos-bg)}\n"
    ".card.form .group{background:var(--brand)}",
    1,
    "CSS: 句型结构卡顶条",
)

sub(
    ".tip{font-size:12.5px;color:var(--tip-ink);line-height:1.6;background:var(--tip-bg);border-left:5px solid var(--tip-line);padding:9px 11px;border-radius:0}",
    """.tip{font-size:12.5px;color:var(--tip-ink);line-height:1.6;background:var(--tip-bg);border-left:5px solid var(--tip-line);padding:9px 11px;border-radius:0}
/* 结构解析 / 所属动词 */
.pa{background:var(--surface);border:2px solid var(--surface-line);border-radius:var(--radius-m);padding:9px 11px;display:flex;flex-direction:column;gap:6px}
.pa .r{display:flex;gap:9px;align-items:baseline}
.pa .r b{flex:0 0 auto;font-size:12.5px;font-weight:800;color:var(--tag-pos-bg)}
.pa .r span{font-size:12.5px;color:var(--muted);line-height:1.5}
.bv{font-size:13.5px;font-weight:800;color:var(--ink);line-height:1.5}
.bv small{font-size:11.5px;font-weight:600;color:var(--muted)}
.bv .refl{color:var(--brand)}""",
    1,
    "CSS: 解析块",
)

# ══════════════════════════════════════════════════════════
# 2. HTML：顶栏加「词本」按钮、main 加首页容器
# ══════════════════════════════════════════════════════════
sub(
    """<header class="topbar">
  <div class="tb-row">
    <div class="brand">🇪🇸 西语 A1 单词本 <small>VOCABULARIO</small></div>""",
    """<header class="topbar">
  <div class="tb-row">
    <button class="icon-btn" id="homeBtn">☰ 词本</button>
    <div class="brand">🇪🇸 <span id="brandName">西语单词本</span><small id="brandSub">VOCABULARIO</small></div>""",
    1,
    "HTML: 顶栏",
)

sub(
    """<main id="viewport">
  <div id="track"></div>
</main>""",
    """<main id="viewport">
  <section id="home"></section>
  <div id="track"></div>
</main>""",
    1,
    "HTML: 首页容器",
)

# ══════════════════════════════════════════════════════════
# 3. DATA 拆分 + BOOKS 注册表 + 进度分区
# ══════════════════════════════════════════════════════════
sub("const DATA = [", "const DATA_A1 = [", 1, "DATA → DATA_A1")

mod1_path = ROOT / "scripts" / "data_mod1.js"
if mod1_path.exists():
    mod1_src = mod1_path.read_text(encoding="utf-8").strip()
else:
    mod1_src = "const DATA_MOD1 = [];"

sub(
    't:"以 -e 结尾阴阳性同形；tiempo libre 是「业余时间」；反义 ocupado。"}\n];',
    't:"以 -e 结尾阴阳性同形；tiempo libre 是「业余时间」；反义 ocupado。"}\n];\n\n'
    "/* ============ 单词本（词库）注册表 ============ */\n"
    + mod1_src
    + "\nconst BOOKS=[\n"
    '  {id:"a1",name:"A1单词",short:"A1",data:DATA_A1,key:"es_a1_vocab_v1"},\n'
    '  {id:"mod1",name:"现代西班牙语（一）",short:"现代西语（一）",data:DATA_MOD1,key:"es_a1_vocab_mod1"}\n'
    "];",
    1,
    "BOOKS 注册表",
)

sub(
    """const CJ_LABEL=["yo","tú","él / ella / ud.","nosotros","vosotros","ellos / uds."];
const KEY="es_a1_vocab_v1";
let store={}; try{store=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){store={}}
/* 记录以「单词」为键：增删词、重排分组都不会错位。旧版按序号存，这里自动迁移一次。 */
const sk=i=>DATA[i].w;
(function migrate(){let changed=false;const out={};Object.keys(store).forEach(k=>{if(/^\\d+$/.test(k)){const d=DATA[+k];if(d)out[d.w]=store[k];changed=true}else out[k]=store[k]});if(changed){store=out;try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}})();
let filter="unseen", order=[], idx=0;""",
    """const CJ_LABEL=["yo","tú","él / ella / ud.","nosotros","vosotros","ellos / uds."];
/* 每本词库一套独立存储：A1 沿用旧 key，历史进度直接继承；新书用独立 key，互不影响。 */
let cur=0, DATA=DATA_A1, KEY=BOOKS[0].key, store={}, view="home";
const sk=i=>DATA[i].w;
function loadStore(){
  store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){store={}}
  /* 记录以「单词」为键：增删词、重排分组都不会错位。旧版按序号存，这里自动迁移一次。 */
  let changed=false;const out={};
  Object.keys(store).forEach(k=>{if(/^\\d+$/.test(k)){const d=DATA[+k];if(d)out[d.w]=store[k];changed=true}else out[k]=store[k]});
  if(changed){store=out;try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
}
loadStore();
let filter="unseen", order=[], idx=0;""",
    1,
    "进度分区存储",
)

# ══════════════════════════════════════════════════════════
# 4. 详解区三类分支
# ══════════════════════════════════════════════════════════
sub(
    """function detailHTML(d){
  const coll=d.c.map(x=>`<div class="row"><span class="es">${esc(x[0])}</span><span class="zh">${esc(x[1])}</span></div>`).join("");
  return `<div class="dsec"><h4>例句 · EJEMPLO</h4>
      <div class="esline">${esc(d.ex)}<span class="spk" data-say="${esc(d.ex)}">▶ 朗读</span></div>
      <div class="zhline">${esc(d.ez)}</div></div>
    <div class="dsec"><h4>常见固定搭配 · COLOCACIONES</h4><div class="coll">${coll}</div></div>
    ${d.v?`<div class="dsec"><h4>一般现在时变位 · PRESENTE</h4><div class="conj">${d.v.map((f,k)=>`<div class="cj"><span class="p">${CJ_LABEL[k]}</span><b class="f">${esc(f)}</b><span class="spk" data-say="${esc(f)}">▶</span></div>`).join("")}</div></div>`:""}
    ${d.t?`<div class="dsec"><h4>语法小注 · NOTA</h4><div class="tip">${esc(d.t)}</div></div>`:""}`;
}""",
    """function conjBlock(varr){
  if(!varr||!varr.length)return "";
  return `<div class="dsec"><h4>一般现在时变位 · PRESENTE</h4><div class="conj">${varr.map((f,k)=>`<div class="cj"><span class="p">${CJ_LABEL[k]}</span><b class="f">${esc(f)}</b><span class="spk" data-say="${esc(f)}">▶</span></div>`).join("")}</div></div>`;
}
function detailHTML(d){
  const coll=(d.c||[]).map(x=>`<div class="row"><span class="es">${esc(x[0])}</span><span class="zh">${esc(x[1])}</span></div>`).join("");
  const exBlk=`<div class="dsec"><h4>例句 · EJEMPLO</h4>
      <div class="esline">${esc(d.ex)}<span class="spk" data-say="${esc(d.ex)}">▶ 朗读</span></div>
      <div class="zhline">${esc(d.ez)}</div></div>`;
  const collBlk=`<div class="dsec"><h4>常见固定搭配 · COLOCACIONES</h4><div class="coll">${coll}</div></div>`;
  const tipBlk=d.t?`<div class="dsec"><h4>语法小注 · NOTA</h4><div class="tip">${esc(d.t)}</div></div>`:"";
  /* 变位形式：先给所属动词，再把该动词的完整变位表摊开 */
  if(d.k==="form"){
    const bv=(DATA||[]).find(x=>x.w===d.base);
    const head=bv?`<div class="dsec"><h4>所属动词 · VERBO</h4><div class="bv">${esc(bv.w)} <small>（${esc(bv.m)}）${/prnl/.test(bv.pe||"")?'<span class="refl">· 自反动词</span>':""}</small></div></div>`:"";
    return head+conjBlock(bv?bv.v:null)+exBlk+collBlk+tipBlk;
  }
  /* 句型结构：结构解析置顶 */
  if(d.k==="struct"){
    const pa=(d.p||[]).map(r=>`<div class="r"><b>${esc(r[0])}</b><span>${esc(r[1])}</span></div>`).join("");
    return `<div class="dsec"><h4>结构解析 · ANÁLISIS</h4><div class="pa">${pa}</div></div>`+exBlk+collBlk+tipBlk;
  }
  return exBlk+collBlk+conjBlock(d.v)+tipBlk;
}""",
    1,
    "详解区三类分支",
)

# ══════════════════════════════════════════════════════════
# 5. 卡片渲染：kind 分支 + 发音目标
# ══════════════════════════════════════════════════════════
sub(
    """    card.className="card";card.dataset.i=i;card.dataset.w=d.w;card.dataset.solved=solved?"1":"0";""",
    """    card.className="card"+(d.k?" "+d.k:"");card.dataset.i=i;card.dataset.w=d.w;card.dataset.solved=solved?"1":"0";""",
    1,
    "卡片 kind class",
)

sub(
    """        <div class="wordrow"><h1 class="word">${esc(d.w)}</h1><div class="wordbtns"><button class="speak" data-say="${esc(d.w)}" title="朗读单词" aria-label="朗读单词">${SPK_SVG}</button><button class="copy" data-copy="${esc(d.w)}" title="复制单词" aria-label="复制单词">${COPY_SVG}</button></div></div>
        <div class="pron">${esc(d.pron)}</div>""",
    """        <div class="wordrow"><h1 class="word${d.k==="struct"?" mono":""}">${esc(d.w)}</h1><div class="wordbtns"><button class="speak" data-say="${esc(d.say||d.w)}" title="朗读单词" aria-label="朗读单词">${SPK_SVG}</button><button class="copy" data-copy="${esc(d.w)}" title="复制单词" aria-label="复制单词">${COPY_SVG}</button></div></div>
        <div class="pron">${esc(d.pron)}</div>""",
    1,
    "卡片发音目标",
)

# ══════════════════════════════════════════════════════════
# 6. 删除「答对了」提示
# ══════════════════════════════════════════════════════════
sub(
    """    fb.className="fb ok";fb.textContent="✅ 答对了！详解已解锁，现在可以标记「记住」";""",
    """    fb.className="fb ok";fb.textContent="";""",
    1,
    "删除「答对了」提示",
)

# ══════════════════════════════════════════════════════════
# 7. 首页逻辑 + 路由
# ══════════════════════════════════════════════════════════
sub(
    """function updateChrome(){
  const total=order.length+(order.length?1:0);
  const ok=count("ok"), no=count("no"), unseen=DATA.length-ok-no;""",
    """/* ---------- 单词本首页 ---------- */
function readStoreOf(b){
  let s={};
  try{s=JSON.parse(localStorage.getItem(b.key)||"{}")||{}}catch(e){s={}}
  const out={};
  Object.keys(s).forEach(k=>{if(/^\\d+$/.test(k)){const d=b.data[+k];if(d)out[d.w]=s[k]}else out[k]=s[k]});
  return out;
}
function renderHome(){
  $("#home").innerHTML=`<div class="home-hd"><h2>选择一本开始</h2><p>两本词库完全独立，进度各自记录</p></div>`+
  BOOKS.map((b,k)=>{
    const st=readStoreOf(b);
    const ok=Object.values(st).filter(v=>v==="ok").length;
    const no=Object.values(st).filter(v=>v==="no").length;
    const total=b.data.length||1;
    const pct=Math.round(ok/total*100);
    const tag=ok||no?'<span class="bk-tag doing">学习中</span>':'<span class="bk-tag todo">未开始</span>';
    const name=k?' m2':'';
    return `<div class="bk"><div class="bk-top" style="background:${k?'var(--tag-pos-bg)':'var(--brand)'}"></div>
      <div class="bk-bd">
        <div class="bk-hd"><span class="bk-name${name}">${esc(b.name)}</span>${tag}<span class="bk-num">${ok} / ${b.data.length}</span></div>
        <div class="bk-prog"><div class="bk-pbar"><div class="bk-pfill" style="width:${pct}%"></div></div><span class="bk-pct">${pct}%</span></div>
        <div class="bk-ft"><span class="bk-stat">✓ 已记住 ${ok} · ✗ 没记住 ${no}</span>
          <button class="bk-go${name}" data-book="${k}">${ok||no?'继续背诵 →':'开始背诵 →'}</button></div>
      </div></div>`;
  }).join("")+'<div class="home-note">词库将陆续扩充，学习进度自动保存在本机</div>';
}
function updateTop(){
  const home=view==="home", b=BOOKS[cur];
  const show=(id,on)=>{const el=document.getElementById(id);if(el)el.style.display=on?"":"none"};
  show("homeBtn",!home);show("seg",!home);show("stat",!home);show("vocabBtn",!home);show("resetBtn",!home);
  const pb=document.querySelector(".topbar .pbar");if(pb)pb.style.display=home?"none":"";
  const bn=document.getElementById("brandName"),bs=document.getElementById("brandSub");
  if(bn)bn.textContent=home?"西语单词本":b.name;
  if(bs)bs.textContent=home?"VOCABULARIO":"";
}
function showHome(){
  view="home";
  $("#home").classList.add("on");$("#track").classList.add("off");
  renderHome();updateTop();
}
function enterBook(k){
  cur=k;DATA=BOOKS[k].data;KEY=BOOKS[k].key;loadStore();
  view="study";
  $("#home").classList.remove("on");$("#track").classList.remove("off");
  filter="unseen";buildOrder();updateTop();
}
$("#home").addEventListener("click",e=>{
  const b=e.target.closest("[data-book]");if(!b)return;
  enterBook(+b.dataset.book);
});
$("#homeBtn").addEventListener("click",showHome);

function updateChrome(){
  const total=order.length+(order.length?1:0);
  const ok=count("ok"), no=count("no"), unseen=DATA.length-ok-no;""",
    1,
    "首页逻辑",
)

sub(
    """  document.querySelectorAll("#seg button").forEach(b=>b.classList.toggle("on",b.dataset.f===filter));
}""",
    """  document.querySelectorAll("#seg button").forEach(b=>b.classList.toggle("on",b.dataset.f===filter));
  updateTop();
}""",
    1,
    "updateTop 联动",
)

# ══════════════════════════════════════════════════════════
# 8. 重置文案带书本名；键盘在首页不翻页
# ══════════════════════════════════════════════════════════
reset_old = 'if(confirm("确定清空全部学习记录，从头再刷一遍吗？"))'
reset_new = 'if(confirm(`确定清空《${BOOKS[cur].name}》的全部学习记录吗？`))'
sub(reset_old, reset_new, 2, "重置文案带书本名")

sub(
    """  if(e.key==="ArrowRight"||e.key==="ArrowDown"||e.key==="PageDown"||e.key===" "){e.preventDefault();go(1)}""",
    """  if(view==="home")return;
  if(e.key==="ArrowRight"||e.key==="ArrowDown"||e.key==="PageDown"||e.key===" "){e.preventDefault();go(1)}""",
    1,
    "首页禁用翻页键",
)

# ══════════════════════════════════════════════════════════
# 9. 启动：先进首页
# ══════════════════════════════════════════════════════════
sub(
    """buildOrder();
</script>""",
    """showHome();
</script>""",
    1,
    "启动进首页",
)

HTML.write_text(src, encoding="utf-8")

print(f"[OK] 改造完成，共 {len(changes)} 处：")
for c in changes:
    print(f"  - {c}")
print(f"文件：{HTML}")
print(f"备份：{BACKUP}")
