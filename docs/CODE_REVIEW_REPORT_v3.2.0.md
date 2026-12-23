> **归档说明**：本报告针对 tag `v3.2.0`（commit `7892a7c`）的检视结果。
> 逐项修复情况见 `docs/CODE_REVIEW_FIXES_v3.2.1.md`。

# 代码检视报告（es-a1-vocab · v3.2.0）

- **检视范围**：全仓源码与构建链路（单文件网页应用、Android WebView 封装与打包脚本、词库与音频生成/校验脚本、仓库卫生与配置）
- **当前基线**：`main` 分支 `7892a7c`（tag `v3.2.0`），核心代码约 7,344 行，涵盖 2 本词库（A1 510 词 + 现代西班牙语一 303 词）与 1,911 段离线音频
- **自动化检查现状**：`scripts/test_v32.py`、`scripts/verify_audio.py`、`scripts/verify_conjugations.py` 当前均通过；但本次检视通过静态审查与全量词条脚本审计，发现了若干现有测试未覆盖的**高优先级缺陷、安全风险与数据错误**。

---

## 一、总体评价与问题汇总

项目整体结构清晰、零依赖、单文件网页与零权限 Android WebView 方案轻巧实用，且具备较好的动词变位外部权威源校验与自测意识。但伴随 v3.2.0 引入多词库架构与《现代西班牙语（一）》新词库，在 **Android WebView 桥接、存储键设计、音频映射提取、构建安全与新词库数据质量** 上暴露出以下问题：

| 严重级别 | 数量 | 核心问题概览 |
| :--- | :---: | :--- |
| **P0 · 严重（阻断功能/安全泄露）** | 4 | APK 中重置按钮完全失效（缺 `WebChromeClient`）；构建/验证脚本硬编码签名密钥密码；新词库 7 组同形词进度键冲突导致无法学完 100%；2 条动词选择题出现重复正确答案 |
| **P1 · 高（明显功能/数据缺陷）** | 5 | 13 条词卡词性角标渲染字面量 `undefined`；5 条句型结构离线发音全部未命中 `AUDIO_MAP`；`MainActivity` 音频资源释放与线程安全隐患；`build_v3.sh` 吞掉 `javac` 编译错误；`conj_engine.py` 存在拼写与正字法规则错误 |
| **P2 · 中（体验/性能/维护性）** | 6 | 词库面板标题硬编码 `A1 词库`；全量一次性渲染 511 张卡片 DOM；280ms 自动翻页定时器未在切换时取消；Android 返回键不支持关闭弹窗/返回首页；新词库例句/搭配混入英文与语法错误；状态栏配色未随黑白灰主题同步 |
| **P3 · 低（工程规范与仓库卫生）** | 4 | `.git` 体积膨胀（84MB，含 22MB APK 与 26MB 音频）；`.keystore_backup` 存于仓库根目录；死代码与漂移脚本（`patch_v32.py`、`GORDER`、`.word.mono`）；`README.md` 与测试脚本细节过时 |

---

## 二、P0 严重问题（建议优先修复）

### 1. Android APK 内「重置记录」按钮完全失效（缺少 `WebChromeClient`）
- **位置**：[scripts/make_project.py](file:///Users/lork/code/es-a1-vocab/scripts/make_project.py#L147-L149)、[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1538)
- **问题描述**：网页端点击顶栏「重置」或总结卡「重置记录」依赖原生 `window.confirm(...)` 弹窗确认。但 `MainActivity.java` 只调用了 `web.setWebViewClient(new WebViewClient())`，**未设置 `WebChromeClient`**。在 Android `WebView` 中，缺少 `WebChromeClient` 时 `confirm()` 不会弹窗，而是静默返回 `false`，导致 APK 内无法清空学习记录。
- **修复建议**：
  1. 在 `MainActivity.java` 中补充 `web.setWebChromeClient(new WebChromeClient());`；
  2. 或在网页内实现自定义扁平风格确认弹框，替代浏览器原生 `confirm()`，同时统一 Web 与 App 的视觉风格。

### 2. Git 仓库中硬编码签名密钥密码与个人本机路径
- **位置**：[scripts/build_v3.sh](file:///Users/lork/code/es-a1-vocab/scripts/build_v3.sh#L49-L51) & [L105-L106](file:///Users/lork/code/es-a1-vocab/scripts/build_v3.sh#L105-L106)、[scripts/verify_v3.py](file:///Users/lork/code/es-a1-vocab/scripts/verify_v3.py#L31) & [L108](file:///Users/lork/code/es-a1-vocab/scripts/verify_v3.py#L108)
- **问题描述**：
  - `build_v3.sh` 与 `verify_v3.py` 均在 Git 跟踪代码中明文写入了签名密钥别名与口令：`--ks-key-alias esa1 --ks-pass pass:esa1vocab2026 --key-pass pass:esa1vocab2026`。
  - 两处脚本同时硬编码了个人目录路径 `/Users/lork/WorkBuddy/2026-12-01-11-21-18/西语A1-签名密钥.keystore`。
- **修复建议**：
  - 改为通过环境变量（如 `KS_PASS` / `KS_ALIAS`）或 `apksigner --ks-pass env:KS_PASS` 传入，移除明文密码与个人路径；
  - 若仓库为公开仓库，建议轮换密钥（注意：轮换会导致旧版 APK 无法覆盖安装，需权衡并在 Release 说明）。

### 3. 新词库存在 7 组同形词键冲突，进度互相覆盖且永远无法达到 100%
- **位置**：[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1314) & [L1473](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1473)
- **问题描述**：
  - 学习记录键定义为 `const sk = i => DATA[i].w`。经全量审计，`DATA_MOD1` 中有 **7 个词条的 `w` 重复出现 2 次**：`ellos`、`el`、`los`、`las`、`chino`、`tarde`、`qué`（共涉及 14 条记录，如 `tarde` 分别作名词「下午」和副词「晚」，`qué` 分别作形容词「多么」和疑问代词「什么」）。
  - 后果 1：标记其中一条为「已记住」，另一条不同词性/词义的同形词也会被直接标记为「已记住」。
  - 后果 2：顶栏与总结卡按 `unseen = DATA.length - count("ok") - count("no")` 计算，其中 `count()` 统计 `Object.values(store)`。由于 303 条数据最多只有 296 个唯一 `w` 键，**即使全部刷完，`unseen` 也会永久卡在 7，进度条最高只能到 98%**。
- **修复建议**：
  - 为 `DATA_MOD1`（或所有词条）引入稳定唯一 ID（如 `id` 字段，或在同形词上采用 `d.id || d.w`），并在 `loadStore()` 中保留对旧键的平滑兼容；
  - 同时将 `count()` 改为遍历 `DATA` 统计，避免因词库增删导致 `store` 中残留历史键引发计数越界（甚至出现负数 `unseen`）。

### 4. 新词库 2 条动词测验出现重复正确答案（`m` 出现在干扰项 `d` 中）
- **位置**：[scripts/data_mod1.js](file:///Users/lork/code/es-a1-vocab/scripts/data_mod1.js) 与 [西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html) 中的 `tener`、`haber`
- **问题描述**：
  - `tener`：`m: "有"`，`d: ["是", "有", "在"]`
  - `haber`：`m: "有"`，`d: ["是", "有", "在"]`
  - 答题界面会出现两个完全相同的「有」选项，用户选到干扰项里的「有」会被判错。
- **修复建议**：
  - 修正 `tener` 与 `haber` 的干扰项（例如替换为 `["是", "去", "在"]` 或 `["来", "说", "看"]`）；
  - 在 `scripts/build_mod1_data.py` 与 `scripts/test_v32.py` 中增加断言：`d.m not in d.d` 且 `len(set(d.d)) == 3`。

---

## 三、P1 高优先级问题

### 1. 13 张新词库卡片的词性标签渲染出字面量 `undefined`
- **位置**：[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1384)
- **问题描述**：
  ```js
  <span class="tag pos"><b>${esc(d.pos)}</b><em>${esc(d.pe)}</em></span>
  ```
  `DATA_MOD1` 中有 **13 条词条未提供 `pe` 字段**（`buenos días`、`mucho gusto`、`¡Qué va!`、`Cuba`、`China`、`Alemania`、`Lima`、`Perú`、`España`、`lo mismo`、`por la tarde`、`por la noche`、`trabajo de casa`）。`esc(undefined)` 会执行 `String(undefined)`，在卡片上直接显示 `地名 undefined`、`固定短语 undefined`。
- **修复建议**：
  - 渲染处做空值保护：`${d.pe ? `<em>${esc(d.pe)}</em>` : ""}`；
  - 在 `test_v32.py` 中校验或为这 13 条补齐合理的 `pe` 缩写。

### 2. 5 条句型结构卡片全部未命中离线音频 `AUDIO_MAP`
- **位置**：[scripts/gen_audio.py](file:///Users/lork/code/es-a1-vocab/scripts/gen_audio.py#L76-L89)、[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1380)
- **问题描述**：
  - 前端按钮绑定的是 `data-say="${esc(d.say || d.w)}"`，5 条句型结构设置了自然读法 `say` 字段：
    - `volver a + inf.` → `volver a más infinitivo`
    - `llevar + 表示时间的名词 + 地点` → `llevar más`
    - `no... hasta` → `no hasta`
    - `al + inf.` → `al más infinitivo`
    - `tener que + inf.` → `tener que más infinitivo`
  - 但 `gen_audio.py` 提取 `data_mod1.js` 时只读取了 `w`、`ex`、`v`，**遗漏了 `say` 字段**。导致：
    1. 离线音频实际合成的是含符号甚至中文的 `w`（如 `"llevar + 表示时间的名词 + 地点"`）；
    2. App 内点击朗读传入 `d.say` 时全部 `AUDIO_MAP` 未命中，被迫回退到系统 TTS。
- **修复建议**：
  - 修改 `gen_audio.py`，对每条记录优先提取 `say` 字段（若无则用 `w`）生成音频与映射；
  - 在 `verify_audio.py` 中同步校验 `(d.say || d.w) in amap`。

### 3. `MainActivity.java` 音频播放器存在资源泄漏与并发隐患
- **位置**：[scripts/make_project.py](file:///Users/lork/code/es-a1-vocab/scripts/make_project.py#L162-L185) & [L218-L231](file:///Users/lork/code/es-a1-vocab/scripts/make_project.py#L218-L231)
- **问题描述**：
  1. `playAudio()` 创建 `MediaPlayer` 后未设置 `OnCompletionListener`，播放完毕后原生音频句柄一直驻留直到下次点击或退出；
  2. 若 `setDataSource()` 或 `prepare()` 抛出异常，`afd` 与新创建的 `mp` 均未在 `finally`/`catch` 中关闭/释放；
  3. `onDestroy()` 释放 `player` 时未加锁，与 `@JavascriptInterface` 后台线程中的 `synchronized (Bridge.this)` 存在竞态；
  4. `getAssets().openFd("audio/" + name)` 未校验 `name` 格式（虽为本地可信页面，仍建议做白名单正则校验 `^[a-zA-Z0-9._-]+$`）。
- **修复建议**：
  - 在 `try-with-resources` 中管理 `AssetFileDescriptor`，失败时立即 `mp.release()`；
  - 统一抽取 `private synchronized void releasePlayer()` 供 `playAudio()`、`OnCompletionListener` 和 `onDestroy()` 调用。

### 4. `build_v3.sh` 静默吞掉 `javac` 编译错误
- **位置**：[scripts/build_v3.sh](file:///Users/lork/code/es-a1-vocab/scripts/build_v3.sh#L79-L80)
- **问题描述**：
  ```bash
  "$JDK/bin/javac" ... 2>&1 | grep -v "^warning:" || true
  ```
  由于脚本未开启 `set -o pipefail` 且末尾加了 `|| true`，当 `MainActivity.java` 出现语法错误导致 `javac` 失败时，构建脚本不会中止，而是继续执行 `d8` 并可能给出误导性报错或打入空/旧字节码。
- **修复建议**：
  - 使用 `set -euo pipefail`，将 `javac` 与输出过滤拆开，或使用 `-Xlint:none` 替代 `grep -v` + `|| true`。

### 5. `conj_engine.py` 存在变位拼写错误与失效的正字法规则
- **位置**：[scripts/conj_engine.py](file:///Users/lork/code/es-a1-vocab/scripts/conj_engine.py#L46-L79) & [L112-L125](file:///Users/lork/code/es-a1-vocab/scripts/conj_engine.py#L112-L125)
- **问题描述**：
  1. **拼写错误**：第 70 行 `"convertir": ["conviertes", "conviertes", ...]`，`yo` 变位错写成了 `conviertes`（应为 `convierto`）。
  2. **正字法规则错误（`_orth`）**：
     - `-ar` 词干以 `z` 结尾时，代码在一般现在时 `yo` 变位执行 `z→c`（`cruzar` → `cruco`）。实际上 `-zar` 的 `z→c` 只发生在 `e` 前（简单过去时/虚拟式），一般现在时 `yo` 词尾是 `-o`，应保持 `z`（`cruzo`、`empiezo`、`organizo`）。现有词库未暴露是因为 `empezar`/`comenzar`/`almorzar`/`organizar` 恰好都写死在了 `STEM_CHANGERS` 中。
     - `-er/-ir` 词干以 `c` 结尾时执行 `c→z`，对 `conocer`/`parecer` 类元音+cer 动词会算出错误的 `conozo`（应为 `c→zc` → `conozco`），仅对辅音+cer（如 `vencer` → `venzo`）成立。
     - `stem.endswith("y")` 分支注释举的 `leer`、`enviar` 词干实际分别是 `le`、`envi`，并不以 `y` 结尾，该规则形同虚设。
  3. **重复与残留键**：`"elegir"` 在 `STEM_CHANGERS` 中重复定义 2 次；`"seguir"`、`"llegar"`、`"encontrar"` 同时出现在 `IRREGULAR` 和 `STEM_CHANGERS`；第 78 行残留调试键 `"empezar2": []`。
- **修复建议**：修正 `convertir`，清理重复/调试键，重写 `_orth()` 并为未在静态表中的 `-zar`/`-cer` 动词补充单元测试。

---

## 四、P2 中优先级问题（体验、性能与内容质量）

### 1. 词库面板标题硬编码为 `📚 A1 词库`
- **位置**：[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L465) & [L1597](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1597)
- **说明**：切换到「现代西班牙语（一）」后打开词库弹窗，标题仍写死为 `📚 A1 词库`。建议在 `openVocab()` 中动态更新为 `📚 ${BOOKS[cur].short} 词库`。

### 2. 全量一次性渲染 511 张卡片 DOM
- **位置**：[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1365-L1416)
- **说明**：每次进入词库或切换筛选 Tab，`render()` 都会一次性创建并挂载全部 511（或 304）个完整 `<section class="card">` 节点。随着后续词库扩充（如接入现代西语二、三册），在低端 Android WebView 上会造成明显卡顿与内存占用。建议改为按需渲染（仅渲染 `idx-1`、`idx`、`idx+1` 或单卡动态更新）。

### 3. `markTimer` 自动翻页定时器未在切换场景时清理
- **位置**：[西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1491-L1503)
- **说明**：点击「记住 / 没记住」后会设置 `setTimeout(() => go(1), 280)`。若用户在 280ms 内快速手动点击「上一个/下一个」、切换筛选 Tab 或点击「☰ 词本」返回首页，该定时器未被 `clearTimeout(markTimer)`，仍会延迟触发一次意外翻页。建议在 `go()`、`buildOrder()`、`showHome()` 中统一清理 `markTimer`。

### 4. Android 返回键体验不够自然
- **位置**：[scripts/make_project.py](file:///Users/lork/code/es-a1-vocab/scripts/make_project.py#L207-L216)
- **说明**：当前在词库弹窗打开、主题弹窗打开、或正在刷词页面按系统返回键，都会直接提示「再按一次退出」，而不是先关闭弹窗或返回首页选本。建议通过 JS 暴露 `window.__onBack()` 钩子：优先关闭弹窗 → 若在刷词页则返回首页 → 在首页时才触发双击退出。

### 5. 新词库（`DATA_MOD1`）部分西语例句与搭配存在语法/混用英文错误
- **位置**：[scripts/data_mod1.js](file:///Users/lork/code/es-a1-vocab/scripts/data_mod1.js) 与 [西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html)
- **检视发现的典型错误**：
  - **混入英文单词**：
    - `doctorado` 搭配：`doctorado en sciences`（应为 `ciencias`）
    - `estudiado` 搭配：`tener studied`、`haber studied mucho`（应为 `estudiado`）
  - **西语语法/变位错误**：
    - `almorzar` 例句：`Almorzo a las dos.`（`o→ue` 词干变化，应为 `Almuerzo a las dos.`；注意其自身变位表 `v` 写的是正确的 `almuerzo`，例句与变位表自相矛盾）
    - `la`（宾格代词词条）例句：`La libro está en la mesa.`（`libro` 为阳性应为 `El libro`，且例句演示的是定冠词而非宾格代词，应改为如 `La veo todos los días.`）
    - `llevar` 搭配：`llevar un hora`（`hora` 为阴性，应为 `una hora`，且译文「带一小时」不通顺）
- **建议**：对 `scripts/build_mod1_data.py` 与 `scripts/coll_mod1.json` 做一次系统校对，尤其排查英文词混入与阴阳性/变位一致性。

### 6. 原生状态栏/窗口底色未随主题切换
- **位置**：[scripts/make_project.py](file:///Users/lork/code/es-a1-vocab/scripts/make_project.py#L139-L146)
- **说明**：`MainActivity` 启动时固定设置状态栏为多巴胺亮紫 (`0xFF5B2BE0`)、窗口底为奶油黄 (`0xFFFFF4DC`)。当用户切换到「黑白灰（mono）」主题时，顶部状态栏仍为亮紫色，割裂感明显。可在 `EsNative` 增加 `setTheme(String theme)` 桥接同步更新状态栏颜色。

---

## 五、P3 低优先级问题（工程规范与仓库卫生）

1. **Git 仓库体积膨胀（`.git` 已达 84 MB）**：
   - 将 22 MB 的二进制 `西班牙语A1单词本.apk` 与 26 MB 的 1,911 个 `.mp3` 直接提交到 Git 历史，后续每次发版更新 APK 都会使 `.git` 线性增长约 22 MB。
   - **建议**：APK 仅通过 GitHub Releases 分发，不纳入 Git 源码树（从仓库移除并加入 `.gitignore`）；音频资产可考虑使用 Git LFS 或独立发布包。
2. **密钥备份文件位于仓库根目录**：
   - `.keystore_backup` 虽已在 `.gitignore` 中忽略、当前未被 Git 跟踪，但放在项目根目录仍存在被压缩包外发、或误执行 `git add -f` 的风险。建议移至仓库外的安全目录（如 `~/.config/es-a1-vocab/`）。
3. **死代码与过时脚本/文档**：
   - [西班牙语A1单词本.html](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1310)：`GORDER` 常量已声明但从未被引用；[L1380](file:///Users/lork/code/es-a1-vocab/西班牙语A1单词本.html#L1380) 添加的 `.word.mono` CSS 类未在 `<style>` 中定义。
   - [scripts/patch_v32.py](file:///Users/lork/code/es-a1-vocab/scripts/patch_v32.py)：属于 v3.1 → v3.2 的一次性迁移脚本，且其 CSS 已与现行 HTML 产生漂移，建议归档或移除。
   - [scripts/verify_v3.py](file:///Users/lork/code/es-a1-vocab/scripts/verify_v3.py#L2-L4)：重复 `import os`；[scripts/test_v32.py](file:///Users/lork/code/es-a1-vocab/scripts/test_v32.py#L153)：`PRON_CASES` 中重复键 `"hola"`。
   - [README.md](file:///Users/lork/code/es-a1-vocab/README.md#L33)：打包步骤 2 仍写着「生成 1408 段 mp3」，未同步更新为 v3.2.0 的 `1911 段`。
4. **Android 过时 API 提醒**：
   - `MainActivity.java` 在 `targetSdkVersion="34"` 下使用了 `onBackPressed()`、`setSystemUiVisibility()`、`setDatabaseEnabled()`、`setForceDarkAllowed()` 等已废弃 API，短期可用，但后续升级至 `targetSdk 35+`（Android 15 强制 Edge-to-Edge）时建议一并迁移。

---

## 六、建议修复优先级路线图

1. **立即修复（v3.2.1 补丁）**：
   - 为 `MainActivity.java` 补上 `WebChromeClient`（修复 APK 重置功能）并完善 `MediaPlayer` 生命周期释放；
   - 修复 `DATA_MOD1` 的 7 组重复 `w` 存储键冲突、2 条重复干扰项（`tener`/`haber`）、13 条缺失 `pe` 导致的 `undefined` 显示、以及明显例句/搭配错误；
   - 修复 `gen_audio.py` 补齐 5 条句型结构 `say` 字段的离线发音映射；
   - 移除 `build_v3.sh` / `verify_v3.py` 中的明文密钥口令与个人绝对路径，并修复 `javac || true` 问题。
2. **下个版本优化（v3.3.0）**：
   - 修正 `conj_engine.py` 并补充自动化边界测试（覆盖干扰项去重、唯一键、字段完整性、`say` 音频覆盖）；
   - 将卡片渲染改为按需/虚拟化渲染，同步优化词库弹窗标题、`markTimer` 清理、Android 返回键与状态栏主题联动；
   - 将二进制 APK 移出 Git 跟踪，仅通过 GitHub Release 附件分发。
