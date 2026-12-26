# 西班牙语单词本

零权限 Android App + 单文件网页的西班牙语单词学习工具，支持多本词库。

- **两本词库**：A1单词（510 词，18 主题）+ 现代西班牙语（一）（303 词，教材 1-3 至 4-3），**完全独立**，同形词可重复，背诵进度互不影响
- **首页选本**：打开 App 先进入单词本选择界面，每本显示名称、词数、双色进度条（已搞定 / 已记住）与统计，点选后进入刷词
- **完整词条模板**：每词配音标、阴阳性、单复数、词性、例句（含中文翻译）、常见固定搭配、语法小注；有明确男女之分的指人名词与代词在释义与四选一选项中显式标明男/女
- **长单词排版与西语规范断行**：卡片单词按长度自适应缩字号优先单行展示；极端窄屏下按 RAE《西班牙语正字法》分音节软连字符规范带 `-` 断行，发音/复制/判题保持纯净原词
- **动词变位**：动词附一般现在时 6 人称变位（yo/tú/él·ella·usted/nosotros/vosotros/ellos），答对后解锁、可点读；自反动词带自反代词
- **变位形式与句型结构**：教材单列的变位形式保留可刷，卡片上摊开所属动词的完整变位表；5 条句型结构使用独立卡片样式
- **小测验（二次巩固）**：刷词页顶栏点击「测验」，针对当前词库「已记住」的词条随机出题（各词库完全独立），展示中文含义与脱敏阴阳性并敲入单词（内置 `á é í ó ú ñ ü` 重音快捷条），完全正确升为「已搞定」，未完全正确退回「没记住」；5 条句型结构直接展示自评；整本全部搞定时触发全本通关结算页
- **词库入口**：顶栏「📚 词库」按钮，全屏面板按主题分组浏览全部单词，支持西语/中文搜索
- 4 选 1 答题，答对才算「记住」；四态进度（未学 / 没记住 / 已记住 / 已搞定）按单词唯一键离线存储（localStorage），不怕增删词错位
- **1914 段离线发音**（单词 + 例句 + 动词变位）打包在 APK 内，无需联网、无需系统 TTS；音源为 Microsoft Edge TTS（`es-ES-ElviraNeural`，常速）
- 刷词界面默认进入「未学」栏位，顶栏支持 4 档筛选（未学 / 没记住 / 已记住 / 已搞定）
- 固定扁平化「多巴胺」配色，纯色块 + 2px 硬描边
- 学习记录存在 App 私有数据区，覆盖升级不丢失

## 文件说明

| 文件 | 说明 |
|---|---|
| `西班牙语A1单词本.html` | 单文件网页版，浏览器直接打开即用 |
| `西班牙语A1单词本.apk` | Android 安装包 v3.3.1（约 24MB，零权限，minSdk 24，1914 段离线发音） |
| `scripts/audio/` | 1914 段 mp3 离线发音（edge-tts 生成，随仓库分发） |
| `scripts/` | 构建与验证脚本；`words.json` A1 词表、`vocab_moderno1.json` 新词库词表、`conjugations.json` 动词变位表 |

## 从源码重新打包 APK（macOS）

构建脚本会自动探测工具链路径，可用环境变量覆盖：`TOOLCHAIN` / `WORK` / `KS` / `KS_PASS` / `KS_ALIAS` / `ICON_SRC`。

1. 准备工具链：JDK 17（Corretto）、Android build-tools 35（aapt2 / d8 / zipalign / apksigner）、platform android-35
2. `pip install edge-tts` 后 `python3 scripts/gen_audio.py` — 用 Microsoft Edge TTS（`es-ES-ElviraNeural`，常速）生成 1914 段 mp3 离线发音与 `audio_map.js` / `speak_fn.js`（已存在的文件自动跳过）
3. `python3 scripts/make_project.py` — 从 HTML 生成 Android WebView 工程（注入 EsNative 桥接 + 生成图标）
4. `bash scripts/build_v3.sh` — 编译、组装、对齐、签名
5. `python3 scripts/verify_v3.py` — 内容断言 + 签名验证 + 桥接冒烟测试

**签名密钥不在仓库里**，需自备并放在仓库外：

```bash
mkdir -p ~/.config/es-a1-vocab
cp <你的.keystore> ~/.config/es-a1-vocab/keystore
printf '你的口令\n' > ~/.config/es-a1-vocab/ks_pass
chmod 600 ~/.config/es-a1-vocab/ks_pass ~/.config/es-a1-vocab/keystore
```

也可用环境变量 `KS=<路径>` 与 `KS_PASS='<口令>'` 直接指定。

## 校验脚本

改动词库或变位数据后，按顺序跑完这一串：

| 脚本 | 检查内容 |
|---|---|
| `test_v32.py` | 核心逻辑自测：变位引擎、词库字段完整性、干扰项、唯一键、音标、HTML 结构、音频资产 |
| `verify_conjugations.py` | 动词变位与**外部权威源**逐条核对（双源交叉 + 三处数据一致性） |
| `prove_reflexive_conjugations.py` | 参考源未收录的自反动词规则实证 |
| `verify_audio.py` | 音频资产：数量、无损坏、映射完整、朗读文本覆盖 |
| `verify_mod1_quality.py` | 新词库数据质量：英文混入、阴阳性一致、例句与变位表矛盾、词性/缩写自洽 |
| `verify_v3.py` | APK 综合校验：包结构、版本、证书、App 内桥接冒烟 |

变位数据的权威参考源已随仓库分发（`scripts/_ref_*.json`），校验可离线执行。

## 图标

App 图标由 `assets_src/app_icon.jpg` 生成：红色圆角方块 + 深蓝书本 + 黄色高亮 + 白色 Ñ。

```bash
python3 scripts/make_icon.py            # 用仓库内源图重新生成各密度 PNG
```

## License

MIT
