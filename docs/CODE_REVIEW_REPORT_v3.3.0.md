# 代码检视报告（es-a1-vocab · v3.3.0）

- **检视对象**：`main` 分支 commit `45c9857`（`feat(v3.3.0): 新增小测验二次巩固功能并移除换肤，仅保留多巴胺风格`）
- **对比基线**：`v3.2.1`（`ae897b8`）
- **检视范围**：v3.3.0 的全部改动（单文件网页、Android `MainActivity` 模板、构建/验证脚本、README/CHANGELOG），以及与「小测验」直接相关的词库数据、发布状态和本机 Git 配置
- **检视方式**：逐行 diff 审查 + 自动化脚本回归 + Chrome 真实 DOM 冒烟 + CDP 移动端视口/伪类验证 + 全量词条静态审计
- **说明**：本报告只记录问题与建议，未修改业务代码

---

## 一、结论摘要

v3.3.0 的**四态进度、去换肤、返回键和通关结算逻辑整体成立**，换肤代码移除得比较干净，APK 版本、签名、音频与构建产物均校验通过。但新增的「小测验」存在一个必须先修的**判题正确性缺陷**：提示信息不足以确定唯一答案，用户写出合法的西语词形会被判错，并从「已记住」直接降级为「没记住」。

| 严重级别 | 数量 | 核心问题概览 |
| :--- | :---: | :--- |
| **P0 · 严重（核心功能误判）** | 1 | 小测验提示存在多解题：A1 有 24 条词条的提示未指明目标词形（23 条丢失阴阳性 + `cuánto` 丢失单复数），MOD1 有 16 组（32 条）词条提示完全相同但答案不同；正确拼写会被判错并降级为「没记住」 |
| **P1 · 高（明显功能缺陷）** | 1 | **存量问题**：360×740 及以下的小屏设备上，学习页底部操作区被裁切且无法滚动；360×640 时「记住了」与翻页栏完全不可见 |
| **P2 · 中（体验/文档/数据）** | 3 | 发布状态与文档不一致（`界面风格对比.png` 已删但 README 仍列出、删除未提交、v3.3.0 未打 tag/未推送）；「已搞定」按钮 hover 被更高优先级样式覆盖导致对比度不足；MOD1 阴阳性表存在多处明显语法数据错误（与 P0 同源） |
| **P3 · 低（工程规范）** | 3 | 本机 `.git/config` 的 `bigFileThreshold=1` / `compression=0` 使 Git 把全部文本当二进制；测验中 Enter 键会劫持聚焦按钮；验证脚本只测「存在性」与 2 个单词，未能发现 P0 |

---

## 二、P0 严重问题

### P0-1 小测验提示不唯一：正确拼写会被判错，并从「已记住」降级为「没记住」

- **位置**：
  - `西班牙语A1单词本.html:1573-1588`（`maskGen`）
  - `西班牙语A1单词本.html:1680-1686`（提示区只展示 `d.m`、`d.pos`、`maskGen(d.gen)`，不展示 `d.num`）
  - `西班牙语A1单词本.html:1702-1715`（`submitQuiz` 用 `normAns(val) === normAns(d.w)` 严格判题，错误即写入 `no`）
  - 数据根因：`scripts/gen_mod1_gender.py:49-50, 58-59, 64-65, 73-78, 90-91, 108-112, 124-128, 134-135, 144-145, 194-195, 245-246`

- **问题描述**：
  测验要求用户「根据中文含义与阴阳性，敲出对应西语单词」，但判题只接受该词条的 `d.w` 精确形式（忽略大小写、归一化空格、允许省略 `¡ !`，**重音必须完全一致**）。当前提示存在两类缺口：

  1. **A1 词库：24 条词条未指明目标词形**
     - A1 中形容词/限定词的 `gen` 常写成 `阳性 bueno / 阴性 buena`、`阳性 uno / 阴性 una` 等格式。
     - `maskGen()` 第一条规则把这整类格式统一折叠为 `阳性 / 阴性变化`，用户无法知道题目要的是阳性形式还是阴性形式。
     - 这一类涉及 `bueno`、`pequeño`、`nuevo`、`bonito`、`mucho`、`poco`、`rojo`、`blanco`、`negro`、`amarillo`、`alto`、`bajo`、`largo`、`corto`、`gordo`、`delgado`、`viejo`、`contento`、`cansado`、`enfermo`、`aburrido`、`divertido`、`uno` 共 23 条。
     - 另有 `cuánto`（疑问词，多少）：`gen` 为 `随名词变化：cuánta / cuántos / cuántas`，`maskGen()` 折叠成 `随名词变化`，但判题只接受阳性单数 `cuánto`；用户输入同样正确的 `cuánta`、`cuántos`、`cuántas` 都会被判错。
     - 例：`bueno` 的提示为「好的 / 形容词 / 性 阳性 / 阴性变化」。用户输入完全合法的阴性形式 `buena`，会被判为「没完全对」，`store["bueno"]` 被改为 `"no"`。

  2. **MOD1 词库：16 组提示相同但答案不同的多解题（32 条词条）**
     - `gen_mod1_gender.py` 把大量**会随性/数变化**的词错误标成 `通性（阴阳性同形）` 或 `无变化`，例如 `nuestro`/`nuestra`、`ese`/`esa`、`este`/`esta`、`mucho`/`mucha`、`todo`/`toda`、`otro`/`otra`、`uno`/`una`、`esos`/`esas`、`estos`/`estas`、`vario`/`varias`、`cuánto`/`cuánta`、`latinoamericano`/`latinoamericana`；`los`/`las`（代词）、`lo`/`la` 标成 `无变化`，`ellos`/`ellas` 标成 `无变化`；`quién`/`quiénes` 都标成 `通性（阴阳性同形）`，而测验又不展示 `num`（单/复数）。
     - 这 16 组词条的 `(中文含义, 词性, maskGen(gen))` 完全相同，但 `d.w` 不同。出题顺序随机，用户即使写出完全正确的西语，也有约一半概率被抽到另一个答案而被判错。
     - 完整 16 组清单（共 32 条）：`los/las`（代词）、`lo/la`（代词）、`nuestro/nuestra`、`quién/quiénes`、`esos/esas`、`ellos/ellas`、`ese/esa`、`latinoamericano/latinoamericana`、`uno/una`、`este/esta`、`mucho/mucha`、`todo/toda`、`vario/varias`、`otro/otra`、`cuánto/cuánta`、`estos/estas`。

- **影响范围**：
  - 共 **56 条**非句型词条受影响（A1 24 条 + MOD1 32 条），占全部 808 条可拼写词条的约 **6.9%**。
  - 这些词条一旦进入 `ok` 状态被抽中测验，用户正确作答仍可能被降级为 `no`，且必须退回 4 选 1 重新答对才能再次测验——直接破坏二次巩固的核心信任。

- **实测证据（Chrome 无头 + 真实页面逻辑）**：

  | 场景 | 提示 | 用户输入 | 结果 |
  | :--- | :--- | :--- | :--- |
  | A1 `bueno` | 好的 / 形容词 / 性 阳性 / 阴性变化 | `buena` | `store["bueno"] = "no"`，UI 显示「没完全对，已退回没记住」 |
  | MOD1 `nuestro` | 我们的 / 形容词 / 性 通性（阴阳性同形） | `nuestra` | `store["nuestro"] = "no"` |
  | MOD1 `nuestra` | 与上一行完全相同 | `nuestro` | 同样会被判错（答案取决于抽到哪一条） |

  全量脚本审计结果：

  ```text
  A1 提示未指明目标词形的词条: 24（「阳性 / 阴性变化」23 条 + 「随名词变化」1 条 cuánto）
  MOD1 提示冲突组: 16 组 / 32 条词条
  按 (m.trim().toLowerCase(), pos, maskGen(gen)) 分组后，含多个不同 d.w 的组: 16
  ```

- **根因**：
  1. `maskGen()` 是「正则脱敏」而不是「按目标词形生成提示」：它为了避免在提示里露出答案，把词形变化信息也一起删掉了；
  2. MOD1 的 `GENDER` 表本身有大量错误标签（存量问题），新测验首次把这些标签当作判题依据，问题才被放大；
  3. 验证脚本只检查 `maskGen` 输出不包含答案（`verify_v3.py:206-211`），没有检查「同一提示是否对应多个答案」。

- **修复建议**：
  1. **不要用泛化的 `阳性 / 阴性变化`**。按当前词条 `d.w` 本身生成非泄题提示：
     - 能判断为阳性形式 → `阳性（m.）`；阴性形式 → `阴性（f.）`；
     - 再结合 `d.num` 标明 `单数` / `复数`（例如 `阳性单数`、`阴性单数`、`阳性复数`、`阴性复数`）；
     - 通性/无性数变化 → `通性（el/la）` / `无变化`；
     - 对 `随名词变化` 的词条同样标明当前目标（如 `cuánto` 显示「阳性单数」，而不是笼统的「随名词变化」）；
     - 动词变位/短语 → `无变化` 或 `按人称变位`。
     这类提示只暴露语法类别，不暴露拼写，足以让答案唯一。
  2. **同步修正 `scripts/gen_mod1_gender.py` 的数据**：
     - 至少把上述 16 组词条改为真实标签，如 `nuestro: 阳性（阴性 nuestra）`、`nuestra: 阴性（阳性 nuestro）`、`ese/esa`、`este/esta`、`mucho/mucha`、`todo/toda`、`otro/otra`、`uno/una`、`esos/esas`、`estos/estas`、`vario/varias`、`cuánto/cuánta`、`latinoamericano/latinoamericana`；
     - `los/las`（代词）标为 `阳性复数` / `阴性复数`，`lo/la` 标为 `阳性` / `阴性`，`ellos/ellas` 同理；
     - `quién/quiénes` 不是阴阳性对，但需要在提示中体现单/复数，或补 `数` 维度；
     - 顺手修复明显错误：`día` 的 `阳性（阴性 día）` 应为 `阳性`；`vario` 的 `单数 varios｜复数 varios` 应为 `单数 vario｜复数 varios`；`los/las` 作冠词时也不应写 `无变化`。
  3. **增加不变量测试**（比字符串存在性检查更有效）：
     - 对全部非 `struct` 词条按「提示 key」分组，断言每个 key 对应的不同 `d.w` 集合大小恒为 1（同形同义重复词除外）；
     - 在浏览器冒烟中至少反向验证：`bueno` 输入 `buena` 必须判错且提示已明确「阳性」，`nuestro`/`nuestra` 的提示必须不同。

---

## 三、P1 高优先级问题

### P1-1【存量】小屏设备上学习页底部操作区被裁切且无法滚动

- **位置**：`西班牙语A1单词本.html:155-162`（`#viewport` 与 `.sheet` 固定 `overflow:hidden`）、`295-323`（移动端间距与按钮高度）
- **问题描述**：
  - 在 360×740 视口下，顶栏换成 3 行（主页/标题、测验/词库/统计/重置、四档筛选），剩余高度不足；卡片 `.sheet` 底部被裁切，「上一个/下一个」只露出顶部一小截。
  - 在 360×640 视口下，卡片底部的「没记住 / 记住了」整行与翻页栏完全在视口之外。
  - `.sheet` 是 `overflow:hidden`，`#viewport` 也是 `overflow:hidden`，页面没有实现上下滑动手势，因此用户**无法通过滚动或滑动**触达这些按钮；答对 4 选 1 后无法点击「记住了」。
- **是否本次引入**：不是。用同一视口渲染 `v3.2.1` 的 HTML，现象完全一致；但 v3.3.0 在顶栏又增加了「测验」按钮与第 4 项统计（`★ 已搞定`），让顶栏第二行更拥挤，建议本次一并修复。
- **实测数据（CDP 设备模拟）**：

  | 视口 | 结果 |
  | :--- | :--- |
  | 390×844 | 卡片完整，操作区与翻页栏可见 |
  | 360×740 | `.sheet` 底部越界，翻页按钮被裁切 |
  | 360×640 | 操作区与翻页栏完全在视口外，且无法滚动 |

- **修复建议**：
  - 在 `@media (max-width:640px)` 或 `@media (max-height:760px)` 中允许 `.sheet` 纵向滚动（`overflow-y:auto; -webkit-overflow-scrolling:touch`），或压缩顶栏为两行/把统计收进图标按钮；
  - 将「360×640 与 360×740 下 `.pager` 与 `.actions` 均在视口内」加入自动化检查（可用 CDP 或 Playwright）。

---

## 四、P2 中优先级问题

### P2-1 发布状态、文档与工作区不一致

- **位置**：`README.md:24`；`CHANGELOG.md:8-14`；Git 工作区
- **问题描述**：
  1. `README.md:24` 仍列出 `界面风格对比.png`（两套主题的界面对比图），但换肤功能已移除，该文件在工作区已被删除（`git status` 显示 ` D 界面风格对比.png`），且这次删除**没有进入** v3.3.0 提交 `45c9857`；
  2. 当前 `main` 领先 `origin/main` 1 个提交，`v3.3.0` 尚未推送、未打 tag（现有 tag 只有 `v3.0`、`v3.1.0`、`v3.2.1`），而 `CHANGELOG.md:8` 明确约定每轮须「提交 → 打 tag → 创建 GitHub Release 并附 APK」。
- **影响**：如果现在直接推送，README 中会出现指向不存在文件的条目；如果只推送代码不处理工作区删除，远端仍保留过时的风格对比图；发布流程也没有闭环。
- **修复建议**：
  - 删除 `README.md` 中的 `界面风格对比.png` 行（可替换为一句「已固定为多巴胺风格，不再提供主题切换」）；
  - 将 `界面风格对比.png` 的删除加入本次提交（或明确恢复该文件）；
  - 推送 `main`，打 `v3.3.0` tag，并按约定发布 GitHub Release 与 APK。

### P2-2 「已搞定」按钮 hover 样式被更高优先级规则覆盖

- **位置**：`西班牙语A1单词本.html:266`、`268-269`、`1382`
- **问题描述**：
  - 学习卡片中的已搞定按钮同时带有 `btn-ok btn-done` 两个类（`1382` 行）。
  - `.btn-ok:not(:disabled):hover { background: var(--brand-dark) }` 的选择器优先级为 `(0,3,0)`，高于 `.btn-done:hover` 的 `(0,2,0)`，因此 hover 时背景变成品牌深粉 `#E01750`，文字仍是 `--done-ink` 深色 `#1A1A1A`。
  - CDP 强制 `:hover` 实测：`class=btn-ok btn-done`，`background = rgb(224, 23, 80)`，`color = rgb(26, 26, 26)`，对比度约 **3.65:1**（14.5px 粗体未达到 WCAG AA 4.5:1）；且与「已搞定」的亮黄色语义不一致。
- **修复建议**：
  - 将规则作用域收窄，例如 `.btn-ok:not(.btn-done):not(:disabled):hover`，或补充 `.btn-ok.btn-done:not(:disabled):hover { background:#F0C400 }`（放在后面且保证优先级足够）。

### P2-3【存量】MOD1 阴阳性表存在多处明显语法数据错误

- **位置**：`scripts/gen_mod1_gender.py`（如 `26` 行 `día`、`32` 行 `ellos`、`49-50` 行 `los/las`、`76` 行 `ellas`、`134` 行 `vario`、`252-253` 行 `lo/la` 等）
- **问题描述**（除 P0 已列的歧义标签外，还会直接展示在学习卡片上）：
  - `día`（名词，天）：`gen` 为 `阳性（阴性 día）`、`num` 为 `单数 día｜复数 días`——`día` 是以 `-a` 结尾的阳性名词，没有所谓阴性 `día`；
  - `los` / `las`（冠词）：`gen` 为 `无变化`，但定冠词本身区分阴阳性；
  - `vario`：`num` 为 `单数 varios｜复数 varios`，与词条 `w:"vario"` 不一致；
  - `primero` / `temprano` 等词在 `pos` 为 `副词` 的同时仍带 `通性（阴阳性同形）` 与复数词形（`单数 temprano｜复数 tempranos`），标签自相矛盾。
- **影响**：学习卡片直接向用户展示错误的语法信息；同时这些错误是 P0 的直接数据来源。
- **修复建议**：
  - 不要只补测验侧补丁；从 `GENDER` 表源头修正，重新生成 `gender_mod1.json` 与 HTML 内 `DATA_MOD1`；
  - 在 `verify_mod1_quality.py` 增加规则：`阳性（阴性 X）` 中的 `X` 不得等于 `w`、`通性（阴阳性同形）` 的词条不得同时成对出现阴阳性变体且标签相同、`num` 的单数形式必须与 `w` 一致。

---

## 五、P3 低优先级问题

### P3-1 本机 `.git/config` 极端配置导致 Git 把全部文本当二进制

- **位置**：`.git/config:8-9`（本机配置，不在版本库中）
- **问题描述**：
  ```ini
  [core]
      compression = 0
      bigFileThreshold = 1
  ```
  `bigFileThreshold = 1` 让超过 1 字节的文件都按大文件/二进制处理，所以 `git show --stat 45c9857` 把 `CHANGELOG.md`、`README.md`、HTML、Python 脚本全部显示为 `Bin ... bytes`，无法进行文本 diff；我核对过这些 blob 均无 NUL 字节、均为正常 UTF-8 LF 文本，问题完全来自本机配置。该配置还会让超过 1 字节的对象不走增量存储，叠加 `compression = 0`（本机写入对象不做 zlib 压缩），长期会放大 `.git` 体积。
- **修复建议**：
  - `git config --unset core.bigFileThreshold`（或设置为 `512m` 之类正常值）；
  - `git config --unset core.compression`（恢复默认 zlib）；
  - 保留同文件里的 `http.postBuffer` / `lowSpeedLimit` 等网络参数不影响本次问题。

### P3-2 小测验中 Enter 键会劫持聚焦按钮

- **位置**：`西班牙语A1单词本.html:1771-1782`（全局 `keydown`），按钮位于 `1677`、`399` 行等
- **问题描述**：
  - 进入测验后，全局 `keydown` 对任意 `Enter` 直接执行 `submitQuiz()` 或 `nextQuiz()` 并 `preventDefault()`。
  - 如果用户用 Tab 聚焦到重音快捷键（`á`、`é`…）、「不会，看答案」或「← 返回」后按 Enter，预期的按钮激活会被拦截：输入框里有内容时会直接提交判题，输入框为空时只是重新聚焦输入框，重音字符不会被插入。
  - 另外未判断 `e.isComposing`，中文输入法组词期间按 Enter 也可能误提交。
- **修复建议**：
  - 仅在焦点位于 `#quizInput` 或 `document.activeElement === document.body` 时处理 Enter；`e.target.closest("button")` 时交还浏览器默认行为；
  - 增加 `if (e.isComposing || e.keyCode === 229) return;`。

### P3-3 验证脚本对本次新功能的覆盖偏「静态存在性」，未能发现 P0

- **位置**：`scripts/test_v32.py:217-223`；`scripts/verify_v3.py:2, 142-144, 204-267`
- **问题描述**：
  - `test_v32.py` 新增的 6 项检查全是子串是否存在（`id="quizView"`、`function maskGen` 等），不验证行为；
  - `verify_v3.py` 的浏览器冒烟只放 2 个单词（`hola`、`adiós`）进测验，`genLeak` 只判断「提示是否包含答案」，没有检查「提示是否对应多个答案」；也没有覆盖全本通关页、A1 形容词提示、键盘事件、hover 样式；
  - 脚本开头 docstring 仍写 `APK v3.1`，Manifest 只校验 `versionName` 未校验 `versionCode`。
- **修复建议**：
  - 把 P0 的「提示 key 唯一性」作为强断言加入 `test_v32.py`（纯词表层面，不需要浏览器）；
  - 冒烟中增加：`bueno` 输入 `buena` 的错答路径、`nuestro/nuestra` 提示差异、全部 `done` 时的通关页、`versionCode == '7'`；
  - 同步更新脚本 docstring 与文件命名（或至少注明 `test_v32.py` 兼容 v3.3+）。

---

## 六、自动化校验结果（检视时实测）

| 检查 | 结果 |
| :--- | :--- |
| `python3 scripts/test_v32.py` | 全部通过（变位引擎、数据完整性、音标、HTML 结构、1911 段音频） |
| `python3 scripts/verify_v3.py` | 全部通过；`versionName: 3.3.0`；签名证书 SHA-256 与 keystore 一致；APK 内 HTML 与工程产物一致；1911 段音频全部 STORED |
| `python3 scripts/verify_audio.py` | 全部通过（1911 个文件、1911 条映射、两本词库词条/例句/变位/结构 say 全覆盖） |
| `python3 scripts/verify_mod1_quality.py` | 全部通过（但未覆盖 P0/P2-3 的阴阳性标签错误） |
| `python3 scripts/verify_conjugations.py` | 80 个与权威源一致、0 个不一致、9 个参考源未收录；A1/MOD1/HTML 三处数据一致 |
| `python3 scripts/prove_reflexive_conjugations.py` | 7 个自反动词全部通过规则论证 |
| APK 清单（`aapt2 dump badging`） | `versionCode='7' versionName='3.3.0'`，无额外权限声明 |
| 全本通关页（A1 全部 `done` 后进入测验） | 正常显示「整本单词全部搞定！」与 `510 ★ 已搞定单词数` |

> 说明：上述脚本全部通过，但 P0-1 仍可由真实浏览器稳定复现，说明现有校验对「多解题」和「提示语义」没有约束力。

---

## 七、v3.3.0 确认无问题的部分

- **换肤移除干净**：HTML 中无 `themeBtn`、`themeMask`、`themeList`、`data-theme="mono"`；`MainActivity` 中 `setTheme` 已删除，改为 `applyDopamineTheme()`；`verify_v3.py` 对原生与网页两端都做了否定断言。
- **四态进度链路一致**：`done` 已贯穿 `buildOrder`/`count`/`mark`/`render`/`renderHome`/`updateChrome`/`vocabRender`/卡片禁用态；`solved` 同时接受 `ok` 与 `done`，已搞定词条不会退回锁定态。
- **首页按要求隐藏「没记住」**：仅展示 `★ 已搞定`、`✓ 已记住` 与双色分段进度条；`readStoreOf` 与 `loadStore` 的旧键迁移逻辑一致。
- **返回键与退出路径**：测验中 `window.__onBack`、Escape、顶部「← 返回」均走 `exitQuiz()`；结算页「查看已搞定」「刷没记住的」会切到对应筛选。
- **安全与转义**：小测验动态内容（`quizUserInput`、提示、答案、例句等）均经 `esc()` 转义；未发现新增 XSS 面。
- **音频与资源**：1911 段离线音频数量、映射、STORED 压缩方式全部正确；测验新增的单词/例句朗读复用现有 `speak()` 桥接，未绕过 `AUDIO_MAP`。

---

## 八、建议处理顺序

1. **先修 P0-1**：把 `maskGen` 改为按当前词条生成「目标性/数」提示，并修正 `gen_mod1_gender.py` 中的错误标签；同时补「提示 key 唯一性」自动测试（P3-3）。
2. **发布前处理 P2-1**：更新 README、把 `界面风格对比.png` 删除提交进去，再推送、打 `v3.3.0` tag 并发布 Release。
3. **体验修复**：P2-2 的 hover 规则；P1-1 的小屏滚动/顶栏压缩（存量但优先级高）；P2-3 的数据表清理。
4. **工程卫生**：恢复 `.git/config` 的正常 `bigFileThreshold` / `compression`；修复测验的 Enter 键处理与输入法组合态保护。

---

## 附：本次检视使用到的关键命令

```bash
# 回归
python3 scripts/test_v32.py
python3 scripts/verify_v3.py
python3 scripts/verify_audio.py
python3 scripts/verify_mod1_quality.py
python3 scripts/verify_conjugations.py
python3 scripts/prove_reflexive_conjugations.py

# 查看 v3.3.0 真实文本 diff（绕过本机 bigFileThreshold=1）
git -c core.bigfilethreshold=512m show --stat 45c9857

# 工作区 / 发布状态
git status --short
git tag --list
git rev-list --left-right --count origin/main...HEAD
```
