# 更新日志 (CHANGELOG)

版本号遵循语义化版本：`主版本.次版本.修订号`
- **修订号**：bug 修复、语音/文案小调整
- **次版本**：新增功能（如双语速、新题型、词库扩容）
- **主版本**：不兼容的改动（如打包方式重构、界面重写）

每次迭代须同步：更新本文件 → 提交 → 打 tag `vX.Y.Z` → 创建 GitHub Release 并附 APK。

## [3.2.0] - 2026-12-23

### 新增功能
- **多单词本架构**：首页改为单词本选择界面，两本词库（A1单词 / 现代西班牙语（一））完全独立，同形词可重复，进度互不影响
  - 首页每本显示名称、词数、背诵进度条、百分比、已记住/没记住数与状态标签
  - 进度分区存储：A1 沿用 `es_a1_vocab_v1`（历史进度原样继承），新书用 `es_a1_vocab_mod1`
- **《现代西班牙语（第一册）》词库**：303 词，来自教材 1-3 / 2-3 / 3-3 / 4-3 单元词汇表，剔除 17 个人名
  - 教材「x, y」并列写法一律拆为两个独立词条（amigo / amiga）
  - 全部词条按存量模板补齐：音标、阴阳性、单复数、例句与中文翻译、常见固定搭配、语法小注
  - 43 个动词附一般现在时 6 人称变位表，自反动词带自反代词（me llamo / te llamas / se llama / nos llamamos / os llamáis / se llaman）
- **变位形式词条**：教材单列的 8 条变位形式（soy / eres / es / somos / son / te llamas / me llamo / se llama）保留在词本中可刷到，卡片上展示所属动词的完整 6 人称变位表
- **句型结构卡片**：5 条句型结构（al + inf. / tener que + inf. / volver a + inf. / no... hasta / llevar + 表示时间的名词 + 地点）使用独立卡片样式，顶部语法紫标识，详解区新增「结构解析」块，答题同为 4 选 1

### 修正
- **动词变位准确性**：引入两个独立的外部西语变位数据集做逐条权威核对（`scripts/verify_conjugations.py`），修正 3 处错误变位
  - `acostarse` → `me acuesto / te acuestas / se acuesta / nos acostamos / os acostáis / se acuestan`（o→ue 词干变化）
  - `parecer` → `parezco / pareces / parece / parecemos / parecéis / parecen`（c→z，yo 变位）
  - `suponer` → `supongo / supones / supone / suponemos / suponéis / suponen`（o→ue 词干变化）
  - 89 个动词全部核对通过：80 个与权威源逐字一致（其中 70 个双源确认），其余 9 个参考源未收录的自反动词通过规则实证（`scripts/prove_reflexive_conjugations.py`）

### 改动
- 移除答题反馈条中的「✅ 答对了！详解已解锁，现在可以标记「记住」」提示
- 离线发音扩充至 **1911 段**（A1 1408 + 新词库 503），音频按全局文本去重共享文件
- 顶栏新增「☰ 词本」按钮，可从刷词界面随时返回首页

### APK
- 重新打包签名 v3.2（versionCode 5 / versionName 3.2.0，与旧版同密钥可覆盖安装）
- 构建与验证脚本适配多词本结构（`verify_v3.py` 增加首页路由、三类卡片、进度分区断言）

## [3.1.0] - 2026-12-02

### 新增功能
- **词库入口**：顶栏新增「📚 词库」按钮，全屏面板按主题分组列出全部 510 词，支持西语/中文搜索，点词可跳转回卡片学习
- **动词变位**：67 个动词补充一般现在时 6 人称变位（yo/tú/él·ella·usted/nosotros/vosotros/ellos），答对后在详解区展示变位表，每格可点发音

### 改动
- 首页默认进入「未学」栏位，移除顶部「全部」筛选按钮（全部逻辑保留给总结卡）
- 离线发音音源由 macOS `say` Mónica 升级为 **Microsoft Edge TTS**（`es-ES-ElviraNeural` 女声，常速），音频改为 mp3 并纳入仓库分发（scripts/audio/）

### Bug 修复
- 移除界面风格弹框中「当前只是预览…」的调试字样
- 修正「性 无性数变化」文案为「性 无变化」（涉及 88 处）
- 修复 APK 内 `speak()` 用 `window.AUDIO_MAP` 判断导致本地音频不触发、全部回退 TTS 的问题（改用 `typeof AUDIO_MAP`）

### APK
- 重新打包签名 v3.1（versionCode 4 / versionName 3.1.0，与旧版同密钥可覆盖安装），约 18MB
- 构建脚本适配项目内路径与 mp3 音频：`make_project.py` / `build_v3.sh` / `verify_v3.py`

## [3.0.0] - 2026-12-02

### 当前状态建档（v3）
- 西班牙语 A1 单词本：510 词、1020 段离线发音
- 单文件网页版 + 零权限 APK（WebView 壳，macOS `say` Mónica 声生成语音）
- 构建脚本：build_v3.sh / gen_audio.py / make_project.py / verify_v3.py / speak_fn.js

### 后续规划
- v3.1.0（待办）：语音升级 edge-tts 神经声线，并增加双语速（慢速跟读 + 常速测试）
