# v3.2.1 检视问题修复记录

对应代码检视报告（针对 tag `v3.2.0` / commit `7892a7c`）的逐项修复情况。

## P0 严重问题

### 1. APK 内「重置记录」按钮失效（缺 WebChromeClient）✅ 已修

- **根因**：`MainActivity.java` 只设置了 `WebViewClient`，未设 `WebChromeClient`。
  Android WebView 在缺少 `WebChromeClient` 时，`window.confirm()` 不弹窗、静默返回 `false`，
  导致「重置记录」与总结卡的「重置记录」按钮完全无效。
- **修复**：`scripts/make_project.py` 生成的 `MainActivity.java` 补上
  `web.setWebChromeClient(new WebChromeClient());`。

### 2. 构建脚本硬编码签名口令与个人路径 ✅ 已修

- **修复**：`build_v3.sh` / `verify_v3.py` 改为从环境变量读取
  `KS` / `KS_PASS` / `KS_ALIAS`，或从仓库外的口令文件
  `~/.config/es-a1-vocab/ks_pass` 读取；移除所有明文口令与个人绝对路径。
- **配套**：密钥已迁出仓库到 `~/.config/es-a1-vocab/keystore`，
  仓库根目录的 `.keystore_backup` 已删除。

### 3. 新词库 7 组同形词键冲突 ✅ 已修

- **根因**：存储键为 `DATA[i].w`，而 `DATA_MOD1` 中 `ellos` / `el` / `los` / `las` /
  `chino` / `tarde` / `qué` 各出现 2 次，导致同形词进度互相覆盖；
  且 `count()` 基于 `Object.values(store)` 统计，303 条只有 296 个唯一键，
  **unseen 永久卡在 7，进度条最高 98%**。
- **修复**：
  - 新增 `assignIds()`，为同形词按出现顺序分配 `w#2` / `w#3` 后缀的唯一 id；
    非同形词的 id 就是单词本身，因此 **A1 词库历史进度键完全兼容，不受影响**。
  - `sk(i)` 改用 `d.id || d.w`。
  - `loadStore()` 支持从旧格式（按序号 / 按单词）平滑迁移到唯一 id。
  - `count()` 改为遍历 `DATA` 统计，避免 store 中残留键导致计数越界或负数。
- **验证**：全库标记「已记住」后 unseen = 0、进度 100%。

### 4. `tener` / `haber` 干扰项含正确答案 ✅ 已修

- **根因**：两者释义都是「有」，干扰项里也有「有」，答题出现两个相同选项。
- **修复**：干扰项改为 `["是", "去", "在"]`。
- **配套**：`test_v32.py` 增加断言 —— 干扰项不含正确答案、三个互不相同。

## P1 高优先级问题

### 1. 13 张卡片词性角标显示 `undefined` ✅ 已修

- **根因**：`esc(undefined)` → `String(undefined)`，卡片直接显示 `地名 undefined`。
  缺 `pe` 的 13 条：`buenos días`、`mucho gusto`、`¡Qué va!`、`Cuba`、`China`、
  `Alemania`、`Lima`、`Perú`、`España`、`lo mismo`、`por la tarde`、
  `por la noche`、`trabajo de casa`。
- **修复**：数据层补齐 `pe`（新增 `DEFAULT_PE` 词性默认缩写 + `PE_DEFAULT` 逐条指定）；
  渲染层加空值保护 `${d.pe ? ... : ""}`（双保险）。

### 2. 5 条句型结构离线发音未命中 ✅ 已修

- **根因**：`gen_audio.py` 提取 `data_mod1.js` 时只读 `w` / `ex` / `v`，**遗漏 `say`**。
  合成的是含中文的 `w`（如 `llevar + 表示时间的名词 + 地点`），
  而前端朗读传的是 `d.say`，App 内被迫回退系统 TTS。
- **修复**：`gen_audio.py` 优先取 `say` 字段；条目切分改用 `_split_entries()`
  （按顶层花括号配对，避免嵌套数组导致正则截断）；`verify_audio.py` 增加
  「say 朗读文本均有映射」与「映射表无中文键」两项断言。

### 3. `MainActivity` 音频资源泄漏与并发隐患 ✅ 已修

- **修复**：
  - 播放完毕通过 `OnCompletionListener` 自动 `release()`；
  - `setDataSource` / `prepare` 抛异常时在 `catch` 中释放 `mp` 与 `afd`；
  - 抽取 `private synchronized void releasePlayer()`，由 `playAudio()`、
    `OnCompletionListener`、`onDestroy()` 共用，消除竞态；
  - 音频文件名白名单校验 `^[A-Za-z0-9._-]+$`；
  - `onDestroy()` 额外清理 WebView（`removeJavascriptInterface` + `destroy()`）。

### 4. `build_v3.sh` 静默吞掉 `javac` 编译错误 ✅ 已修

- **根因**：`javac ... | grep -v "^warning:" || true` —— 未开 `pipefail` 且末尾 `|| true`，
  编译失败不会中止脚本。
- **修复**：`set -euo pipefail`；`javac` 输出先落 `$BUILD/javac.log` 再过滤，
  非零退出码直接 `exit 1` 并打印错误。
- **验证**：注入语法错误后脚本在第 4 步中止（退出码 1）。

### 5. `conj_engine.py` 拼写错误与失效的正字法规则 ✅ 已修

- **修复**：
  - `convertir` 的 yo 变位 `conviertes` → `convierto`；
  - 删除重复的 `elegir`、调试残留键 `empezar2`；
  - **重写 `_orth()` 的正字法规则**：
    - `-er/-ir` 词干以 c 结尾：前一字母是元音 → `c→zc`（conocer→conozco），
      是辅音 → `c→z`（vencer→venzo）；原先一律 `c→z` 会算出错误的 `conozo`。
    - 删除 `-ar` 词干 `z→c` 规则：`z→c` 只在 e/o 前发生（almorzar→almuerzo），
      现在时 yo 词尾是 `-o`，故 cruzar→cruzo、empezar→empiezo。
    - 删除形同虚设的 `stem.endswith("y")` 分支中失效部分（leer/enviar 的词干不以 y 结尾）。
- **配套**：`test_v32.py` 增加 14 个正字法边界用例。

## P2 中优先级问题

### 1. 词库面板标题硬编码「📚 A1 词库」✅ 已修

切换到新词库后动态显示 `📚 ${BOOKS[cur].short} 词库`。

### 2. 全量渲染 511 张卡片 DOM ⏸ 暂不优化

经确认，当前规模（511 / 304 张卡）实测无卡顿，待词库扩至三、四册后再做按需渲染。

### 3. `markTimer` 未在切换场景清理 ✅ 已修

`go()` / `buildOrder()` / `showHome()` / `enterBook()` 统一 `clearTimeout(markTimer)`；
`markTimer` 声明提前到 `buildOrder()` 之前，避免 TDZ。

### 4. Android 返回键体验 ✅ 已修

新增 `window.__onBack()` 钩子，优先级：主题弹窗 → 词库弹窗 → 刷词页返回首页 →
交回原生双击退出。原生侧 `onBackPressed()` 先询问网页。

### 5. 新词库例句/搭配的语法与英文混入 ✅ 已修

- `doctorado en sciences` → `doctorado en ciencias`
- `tener studied` / `haber studied mucho` → `estudiado`
- `Almorzo a las dos.` → `Almuerzo a las dos.`（o→ue 词干变化，与变位表一致）
- `La libro está en la mesa.` → `La veo todos los días.`（libro 阳性；且改为演示宾格代词）
- `llevar un hora` → `llevar una hora`（hora 阴性），译文改为「待了一个小时」
- **配套**：新增 `scripts/verify_mod1_quality.py`，自动检测英文混入、
  阴阳性一致、例句与变位表矛盾、搭配格式。

### 6. 状态栏未随主题同步 ✅ 已修

`EsNative.setTheme(theme)` 桥接，网页 `setTheme()` 时同步原生状态栏与窗口底色；
黑白灰主题用 `#121212` / `#F1F1F1`。

## P3 低优先级问题

1. **`.git` 体积（84MB）** ⏸ 维持现状 —— 经确认 APK 继续入库，音频随仓库分发。
2. **密钥备份位于仓库根目录** ✅ 已修 —— 迁至 `~/.config/es-a1-vocab/`，
   仓库内副本已删除，`.gitignore` 保留忽略规则。
3. **死代码与过时文档** ✅ 已修 ——
   - 删除未引用的 `GORDER` 常量；
   - 补上 `.word.mono` 的 CSS 定义（原先只用了类名没定义样式）；
   - `scripts/patch_v32.py` 归档到 `scripts/archive/`；
   - `verify_v3.py` 去掉重复 `import os`；
   - `test_v32.py` 去掉 `PRON_CASES` 重复键；
   - README 打包步骤 `1408` → `1911`，并补充校验脚本与图标说明。
4. **Android 过时 API** ⏸ 已知 —— `onBackPressed()` 等在 targetSdk 34 下可用，
   迁移到 targetSdk 35+（Edge-to-Edge 强制）时一并处理。

## 附带完成

- **App 图标更换**：`assets_src/app_icon.jpg`（红色圆角方块 + 深蓝书本 + 黄色高亮 + 白色 Ñ）
  → 自动生成 5 个密度 PNG + Android 8+ 自适应图标前景/背景。
  图标生成逻辑独立在 `scripts/make_icon.py`，可用 `ICON_SRC` 指定其他源图。
