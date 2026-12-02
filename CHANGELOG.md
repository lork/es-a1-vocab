# 更新日志 (CHANGELOG)

版本号遵循语义化版本：`主版本.次版本.修订号`
- **修订号**：bug 修复、语音/文案小调整
- **次版本**：新增功能（如双语速、新题型、词库扩容）
- **主版本**：不兼容的改动（如打包方式重构、界面重写）

每次迭代须同步：更新本文件 → 提交 → 打 tag `vX.Y.Z` → 创建 GitHub Release 并附 APK。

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
