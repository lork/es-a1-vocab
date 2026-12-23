# -*- coding: utf-8 -*-
"""
v3.2.1 修复：网页端体验与原生联动（对应检视报告 P2-1 / P2-3 / P2-4 / P2-6）

  P2-1 词库面板标题动态化：切到新词库后不再显示「📚 A1 词库」
  P2-3 markTimer 在 go / buildOrder / showHome / enterBook 时统一清理，
       避免标记后 280ms 内手动操作触发意外翻页
  P2-4 暴露 window.__onBack()：优先关弹窗 → 返回首页 → 交回原生双击退出
  P2-6 主题切换时通过 EsNative.setTheme 同步原生状态栏与窗口底色

用法：python3 scripts/patch_v321_web.py
"""

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "西班牙语A1单词本.html"
BACKUP = pathlib.Path("/tmp/es-v321-pre-web.html")

src = HTML.read_text(encoding="utf-8")
BACKUP.write_text(src, encoding="utf-8")
changes = []


def sub(old, new, count=1, label=""):
    global src
    n = src.count(old)
    if n != count:
        raise SystemExit(f"[FAIL] {label or old[:60]!r} 期望命中 {count} 处，实际 {n} 处")
    src = src.replace(old, new)
    changes.append(label or old[:40])


# ══════════════════════════════════════════════════════════
# P2-1 词库面板标题动态化
# ══════════════════════════════════════════════════════════
sub(
    '<div class="vocab-hd"><b>📚 A1 词库</b><button id="vocabClose" aria-label="关闭">✕</button></div>',
    '<div class="vocab-hd"><b id="vocabTitle">📚 A1 词库</b><button id="vocabClose" aria-label="关闭">✕</button></div>',
    1,
    "P2-1 词库标题加 id",
)

sub(
    """function openVocab(){VMASK.classList.add("open");VSEARCH.value="";vocabRender("");setTimeout(()=>{try{VSEARCH.focus()}catch(e){}},60)}""",
    """function openVocab(){
  /* 标题跟随当前词库 */
  const vt=$("#vocabTitle");
  if(vt)vt.textContent="📚 "+(BOOKS[cur].short||BOOKS[cur].name)+" 词库";
  VMASK.classList.add("open");VSEARCH.value="";vocabRender("");
  setTimeout(()=>{try{VSEARCH.focus()}catch(e){}},60);
}""",
    1,
    "P2-1 标题动态化",
)

# ══════════════════════════════════════════════════════════
# P2-3 markTimer 统一清理
# ══════════════════════════════════════════════════════════
sub(
    """function go(delta){
  const total=order.length+(order.length?1:0);
  const n=Math.max(0,Math.min(total-1,idx+delta));
  if(n===idx)return;
  idx=n;updateChrome();
}""",
    """function go(delta){
  /* 手动翻页时取消待触发的自动翻页，避免 280ms 内误翻 */
  if(markTimer){clearTimeout(markTimer);markTimer=null}
  const total=order.length+(order.length?1:0);
  const n=Math.max(0,Math.min(total-1,idx+delta));
  if(n===idx)return;
  idx=n;updateChrome();
}""",
    1,
    "P2-3 go 清理定时器",
)

sub(
    """function buildOrder(){
  order=DATA.map((_,i)=>i).filter(i=>{const s=store[sk(i)];return filter==="all"||s===filter||(filter==="unseen"&&!s)});
  idx=0; render();
}""",
    """function buildOrder(){
  if(markTimer){clearTimeout(markTimer);markTimer=null}
  order=DATA.map((_,i)=>i).filter(i=>{const s=store[sk(i)];return filter==="all"||s===filter||(filter==="unseen"&&!s)});
  idx=0; render();
}""",
    1,
    "P2-3 buildOrder 清理定时器",
)

sub(
    """function showHome(){
  view="home";""",
    """function showHome(){
  if(markTimer){clearTimeout(markTimer);markTimer=null}
  view="home";""",
    1,
    "P2-3 showHome 清理定时器",
)

sub(
    """function enterBook(k){
  cur=k;DATA=BOOKS[k].data;KEY=BOOKS[k].key;loadStore();""",
    """function enterBook(k){
  if(markTimer){clearTimeout(markTimer);markTimer=null}
  cur=k;DATA=BOOKS[k].data;KEY=BOOKS[k].key;loadStore();""",
    1,
    "P2-3 enterBook 清理定时器",
)

# markTimer 需在 buildOrder 之前声明（它是 let，TDZ 会在 buildOrder 首次调用时报错）
sub(
    """let filter="unseen", order=[], idx=0;""",
    """let filter="unseen", order=[], idx=0, markTimer=null;""",
    1,
    "P2-3 markTimer 提前声明",
)

# 去掉原来位置的 markTimer 声明，避免重复
sub(
    """function cardAt(k){return track.children[k]}
let markTimer=null;""",
    """function cardAt(k){return track.children[k]}""",
    1,
    "P2-3 移除重复声明",
)

# ══════════════════════════════════════════════════════════
# P2-6 主题切换同步原生状态栏
# ══════════════════════════════════════════════════════════
sub(
    """function setTheme(k){
  if(!THEMES.some(t=>t.k===k))k="dopamine";
  document.documentElement.dataset.theme=k;
  try{localStorage.setItem("es_a1_theme",k)}catch(e){}
  document.querySelectorAll("#themeList .tp-item").forEach(b=>b.classList.toggle("on",b.dataset.k===k));
}""",
    """function setTheme(k){
  if(!THEMES.some(t=>t.k===k))k="dopamine";
  document.documentElement.dataset.theme=k;
  try{localStorage.setItem("es_a1_theme",k)}catch(e){}
  document.querySelectorAll("#themeList .tp-item").forEach(b=>b.classList.toggle("on",b.dataset.k===k));
  /* 同步原生状态栏与窗口底色（APK 内生效，网页端无此桥接则静默跳过） */
  try{if(window.EsNative&&EsNative.setTheme)EsNative.setTheme(k)}catch(e){}
}""",
    1,
    "P2-6 主题同步原生",
)

# ══════════════════════════════════════════════════════════
# P2-4 返回键钩子
# ══════════════════════════════════════════════════════════
sub(
    """showHome();
</script>""",
    """/* ---------- Android 返回键钩子 ---------- */
/* 返回 true 表示网页已处理（关弹窗 / 返回首页），原生不再退出 App。
   优先级：主题弹窗 → 词库弹窗 → 刷词页回首页 → 首页不处理（交回原生双击退出） */
window.__onBack=function(){
  try{
    const tm=document.getElementById("themeMask");
    if(tm&&tm.classList.contains("open")){closeTheme();return true}
    const vm=document.getElementById("vocabMask");
    if(vm&&vm.classList.contains("open")){closeVocab();return true}
    if(view!=="home"){showHome();return true}
  }catch(e){}
  return false;
};

showHome();
</script>""",
    1,
    "P2-4 返回键钩子",
)

HTML.write_text(src, encoding="utf-8")

print(f"[OK] 共 {len(changes)} 处：")
for c in changes:
    print(f"  - {c}")
print(f"文件：{HTML}")
print(f"备份：{BACKUP}")
