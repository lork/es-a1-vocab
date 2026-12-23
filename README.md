# 西班牙语单词本

零权限 Android App + 单文件网页的西班牙语单词学习工具，支持多本词库。

- **两本词库**：A1单词（510 词，18 主题）+ 现代西班牙语（一）（303 词，教材 1-3 至 4-3），**完全独立**，同形词可重复，背诵进度互不影响
- **首页选本**：打开 App 先进入单词本选择界面，每本显示名称、词数、背诵进度条与已记住/没记住数，点选后进入刷词
- **完整词条模板**：每词配音标、阴阳性、单复数、词性、例句（含中文翻译）、常见固定搭配、语法小注
- **动词变位**：动词附一般现在时 6 人称变位（yo/tú/él·ella·usted/nosotros/vosotros/ellos），答对后解锁、可点读；自反动词带自反代词
- **变位形式与句型结构**：教材单列的变位形式保留可刷，卡片上摊开所属动词的完整变位表；5 条句型结构使用独立卡片样式
- **词库入口**：顶栏「📚 词库」按钮，全屏面板按主题分组浏览全部单词，支持西语/中文搜索
- 4 选 1 答题，答对才算「记住」；进度按单词本身存储（localStorage），不怕增删词错位
- **1911 段离线发音**（单词 + 例句 + 动词变位）打包在 APK 内，无需联网、无需系统 TTS；音源为 Microsoft Edge TTS（`es-ES-ElviraNeural`，常速）
- 刷词界面默认进入「未学」栏位
- 扁平化「多巴胺」配色，另附黑白灰备选主题，右上角可实时切换
- 学习记录存在 App 私有数据区，覆盖升级不丢失

## 文件说明

| 文件 | 说明 |
|---|---|
| `西班牙语A1单词本.html` | 单文件网页版，浏览器直接打开即用 |
| `西班牙语A1单词本.apk` | Android 安装包 v3.2（约 22MB，零权限，minSdk 24，1911 段离线发音） |
| `界面风格对比.png` | 两套主题的界面对比图 |
| `scripts/audio/` | 1911 段 mp3 离线发音（edge-tts 生成，随仓库分发） |
| `scripts/` | 构建与验证脚本；`words.json` A1 词表、`vocab_moderno1.json` 新词库词表、`conjugations.json` 动词变位表 |

## 从源码重新打包 APK（macOS）

脚本按当时的构建环境写死了 `/tmp/es_apk/` 与工作区路径，复现时需按需调整路径：

1. 准备工具链：JDK 17（Corretto）、Android build-tools 35（aapt2 / d8 / zipalign / apksigner）、platform android-35
2. `pip install edge-tts` 后 `python3 scripts/gen_audio.py --out /tmp/es_apk/audio` — 用 Microsoft Edge TTS（`es-ES-ElviraNeural`，常速）生成 1408 段 mp3 离线发音与 `audio_map.js` / `speak_fn.js`
3. `python3 scripts/make_project.py` — 从 HTML 生成 Android WebView 工程（注入 EsNative 桥接）
4. `bash scripts/build_v3.sh` — 编译、组装、对齐、签名
5. `python3 scripts/verify_v3.py` — 内容断言 + 签名验证 + 桥接冒烟测试

⚠️ `scripts/` 中不含签名密钥。打包需要自备 keystore，修改 `build_v3.sh` 中的密钥参数。

## License

MIT
