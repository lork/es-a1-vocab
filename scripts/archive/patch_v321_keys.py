# -*- coding: utf-8 -*-
"""
v3.2.1 修复：存储键唯一化 + 计数口径修正（对应检视报告 P0-3）

问题：
  DATA_MOD1 有 7 组同形词（ellos/el/los/las/chino/tarde/qué），
  存储键 `sk(i)=DATA[i].w` 导致同形词进度互相覆盖，
  且 count() 基于 Object.values(store) 统计，unseen 永久卡在 7。

方案：
  1. 为每条词条生成稳定唯一 id：
     · 同形词按出现顺序加后缀 `#2` `#3` …
     · 非同形词 id === w（因此 A1 词库的旧键完全兼容，进度不丢）
  2. sk(i) 改用 d.id
  3. count() 改为遍历 DATA 统计，避免 store 残留键导致计数越界/负数
  4. loadStore() 迁移旧键：旧格式按序号存的 → 按 id 存

用法：python3 scripts/patch_v321_keys.py
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "西班牙语A1单词本.html"
BACKUP = pathlib.Path("/tmp/es-v32-pre-v321.html")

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
# 1. 存储键：引入唯一 id
# ══════════════════════════════════════════════════════════
sub(
    """let cur=0, DATA=DATA_A1, KEY=BOOKS[0].key, store={}, view="home";
const sk=i=>DATA[i].w;
function loadStore(){
  store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){store={}}
  /* 记录以「单词」为键：增删词、重排分组都不会错位。旧版按序号存，这里自动迁移一次。 */
  let changed=false;const out={};
  Object.keys(store).forEach(k=>{if(/^\\d+$/.test(k)){const d=DATA[+k];if(d)out[d.w]=store[k];changed=true}else out[k]=store[k]});
  if(changed){store=out;try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
}""",
    """let cur=0, DATA=DATA_A1, KEY=BOOKS[0].key, store={}, view="home";
/* 为每条词条分配稳定唯一 id。
   同形词（教材里同一个词以不同词性/词义出现）按出现顺序加 #2 #3 后缀区分；
   非同形词的 id 就是单词本身，因此 A1 词库的历史进度键完全兼容，不受影响。 */
function assignIds(data){
  const seen={};
  data.forEach(d=>{
    const w=d.w, n=(seen[w]||0)+1;
    seen[w]=n;
    d.id=n>1?(w+"#"+n):w;
  });
  return data;
}
BOOKS.forEach(b=>assignIds(b.data));
const sk=i=>DATA[i].id||DATA[i].w;
function loadStore(){
  store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){store={}}
  /* 键格式演进：
     v1 按序号存（"12"）→ v2 按单词存（"hola"）→ v3 按唯一 id 存（"tarde#2"）。
     这里逐级迁移，旧记录按单词匹配到本词库中第一个同名单词。 */
  let changed=false;const out={};
  const byWord={};
  DATA.forEach(d=>{if(!(d.w in byWord))byWord[d.w]=d.id});
  Object.keys(store).forEach(k=>{
    const val=store[k];
    if(/^\\d+$/.test(k)){
      const d=DATA[+k];
      if(d){out[d.id||d.w]=val;changed=true}
    }else if(k in byWord && byWord[k]!==k){
      /* 旧版按单词存：迁到唯一 id（保留原键以免同形词被误并） */
      out[byWord[k]]=val;changed=true;
    }else{
      out[k]=val;
    }
  });
  if(changed){store=out;try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
}""",
    1,
    "存储键唯一化",
)

# ══════════════════════════════════════════════════════════
# 2. count() 改为遍历 DATA，避免残留键导致计数越界
# ══════════════════════════════════════════════════════════
sub(
    """function count(k){return Object.values(store).filter(v=>v===k).length}""",
    """/* 按当前词库的词条统计，而非按 store 的键数。
   store 里可能残留已删除词条的旧键，直接数 Object.values 会让 unseen 算出负数。 */
function count(k){let n=0;for(let i=0;i<DATA.length;i++){if(store[sk(i)]===k)n++}return n}""",
    1,
    "count 口径修正",
)

HTML.write_text(src, encoding="utf-8")

# 校验
print(f"[OK] 共 {len(changes)} 处：")
for c in changes:
    print(f"  - {c}")
print(f"文件：{HTML}")
print(f"备份：{BACKUP}")

# 检查 HTML 内的 DATA_MOD1 是否需要显式 id 字段
print("\n提示：id 由前端 assignIds() 运行时分配，无需写入数据文件。")
