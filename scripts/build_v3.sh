#!/bin/bash
# 构建签名 APK（macOS）
#
# 注意：使用 set -euo pipefail —— 否则 javac 的失败会被管道吞掉，
# 构建脚本继续往下跑并打出误导性的错误。
#
# 工具链路径自动探测，可用环境变量覆盖：
#   TOOLCHAIN  工具链根目录（默认 /tmp/es_apk/toolchain）
#   KS         签名密钥路径（默认按顺序探测多个位置）
#   WORK       构建工作目录（默认 /tmp/es_apk）
#
# 工具链所需组件（缺失时会提示如何获取）：
#   $TOOLCHAIN/bt/android-*/        build-tools（含 aapt2/d8/zipalign/apksigner）
#   $TOOLCHAIN/jdk/*/Contents/Home   JDK 17
#   $TOOLCHAIN/platform/android-*/   android.jar
set -euo pipefail

APP="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-/tmp/es_apk}"
TOOLCHAIN="${TOOLCHAIN:-$WORK/toolchain}"
PROJ="$WORK/project"
BUILD="$WORK/build"
OUT="$APP/西班牙语A1单词本.apk"

# ── 工具链自动探测 ──
find_dir() { find "$1" -maxdepth 3 -type d -name "$2" 2>/dev/null | head -1; }
# build-tools / platform：目录名形如 android-15 / android-35
BT="$(find_dir "$TOOLCHAIN/bt" 'android-*')"
PLAT="$(find_dir "$TOOLCHAIN/platform" 'android-*')"
# JDK：直接找含 bin/javac 的目录，兼容 jdk/、jdk-17/、amazon-corretto-17.jdk/ 等命名
JDK=""
for cand in $(find "$TOOLCHAIN" -maxdepth 5 -type f -path '*/bin/javac' 2>/dev/null); do
  JDK="$(dirname "$(dirname "$cand")")"; break
done

if [ -z "$BT" ] || [ -z "$JDK" ] || [ -z "$PLAT" ]; then
  echo "错误：构建工具链不完整（TOOLCHAIN=$TOOLCHAIN）" >&2
  echo "  build-tools : ${BT:-缺失}" >&2
  echo "  JDK 17      : ${JDK:-缺失}" >&2
  echo "  platform    : ${PLAT:-缺失}" >&2
  echo "获取方式：" >&2
  echo "  build-tools : https://dl.google.com/android/repository/build-tools_r35-macos.zip" >&2
  echo "  JDK 17      : https://corretto.aws/downloads/latest/amazon-corretto-17-aarch64-macos-jdk.tar.gz" >&2
  echo "  platform    : https://dl.google.com/android/repository/platform-35_r02.zip" >&2
  exit 1
fi

# ── 签名密钥探测（顺序：环境变量 → 仓库外约定路径）──
# 不再内置任何个人绝对路径，也不把密钥放进仓库目录
KS_PASS_FILE="${KS_PASS_FILE:-$HOME/.config/es-a1-vocab/ks_pass}"
KS="${KS:-}"
KS_PASS="${KS_PASS:-}"
KS_ALIAS="${KS_ALIAS:-esa1}"
if [ -z "$KS" ]; then
  for c in \
    "$HOME/.config/es-a1-vocab/keystore" \
    "$HOME/.es_a1_keystore.keystore"; do
    [ -f "$c" ] && { KS="$c"; break; }
  done
fi
if [ -z "$KS" ] || [ ! -f "$KS" ]; then
  echo "错误：找不到签名密钥，无法覆盖安装旧版" >&2
  echo "  可用 KS=<路径> 指定，或放到 ~/.config/es-a1-vocab/keystore" >&2
  exit 1
fi

export JAVA_HOME="$JDK"
export PATH="$JDK/bin:$PATH"

echo "工具链：BT=$BT"
echo "        JDK=$JDK"
echo "        PLAT=$PLAT"
echo "        KS=$KS"

echo "[1/8] 重新生成 App 工程（HTML 注入 / 图标 / Manifest / MainActivity）"
python3 "$APP/scripts/make_project.py"

echo "[2/8] aapt2 compile"
rm -rf "$BUILD/compiled" && mkdir -p "$BUILD/compiled"
"$BT/aapt2" compile --dir "$PROJ/res" -o "$BUILD/compiled/res.zip"

echo "[3/8] aapt2 link"
"$BT/aapt2" link -o "$BUILD/base.apk" -I "$PLAT/android.jar" \
  --manifest "$PROJ/AndroidManifest.xml" -R "$BUILD/compiled/res.zip" \
  --auto-add-overlay --min-sdk-version 24 --target-sdk-version 34

echo "[4/8] javac"
rm -rf "$BUILD/classes" && mkdir -p "$BUILD/classes"
# 编译错误必须让脚本中止：先落盘再过滤，避免管道掩盖 javac 的非零退出码
JAVAC_LOG="$BUILD/javac.log"
if ! "$JDK/bin/javac" -source 8 -target 8 -encoding UTF-8 \
  -classpath "$PLAT/android.jar" -d "$BUILD/classes" \
  "$PROJ/src/com/buddy/esa1vocab/MainActivity.java" >"$JAVAC_LOG" 2>&1; then
  echo "  javac 编译失败：" >&2
  grep -v "^警告:" "$JAVAC_LOG" | grep -v "^注:" >&2 || cat "$JAVAC_LOG" >&2
  exit 1
fi
grep -v "^警告:" "$JAVAC_LOG" | grep -v "^注:" || true

echo "[5/8] d8"
rm -rf "$BUILD/dex" && mkdir -p "$BUILD/dex"
"$BT/d8" --min-api 24 --lib "$PLAT/android.jar" --output "$BUILD/dex" \
  $(find "$BUILD/classes" -name '*.class')

echo "[6/8] 组装 stage 并打包（音频 STORED）"
rm -rf "$BUILD/stage" && mkdir -p "$BUILD/stage/assets/audio"
cp "$BUILD/dex/classes.dex" "$BUILD/stage/"
cp "$PROJ/assets/index.html" "$BUILD/stage/assets/"
cp "$APP/scripts/audio/"*.mp3 "$BUILD/stage/assets/audio/"
cp "$BUILD/base.apk" "$BUILD/unsigned.apk"
(cd "$BUILD/stage" && zip -X -0 -q -r "$BUILD/unsigned.apk" .)

echo "[7/8] zipalign"
"$BT/zipalign" -f -p 4 "$BUILD/unsigned.apk" "$BUILD/aligned.apk"
"$BT/zipalign" -c 4 "$BUILD/aligned.apk" && echo "  zipalign -c 4 OK"

echo "[8/8] apksigner 同密钥重签 v3"
rm -f "$OUT"
# 密钥口令不写入仓库。优先环境变量 KS_PASS，其次读取仓库外的口令文件。
# 注意：较新版 apksigner 的 file: 方式解析有缺陷（报 end of file reached），
# 因此统一用 env: 传递 —— 口令文件内容读入变量后再导出。
if [ -n "$KS_PASS" ]; then
  :
elif [ -f "$KS_PASS_FILE" ]; then
  KS_PASS="$(head -n 1 "$KS_PASS_FILE" | tr -d '\r\n')"
fi
if [ -z "$KS_PASS" ]; then
  echo "错误：未提供签名口令。请设置 KS_PASS 环境变量，或创建 $KS_PASS_FILE" >&2
  echo "  export KS_PASS='...'                       # 环境变量" >&2
  echo "  KS_PASS_FILE=~/.config/es-a1-vocab/ks_pass # 口令文件" >&2
  exit 1
fi
export KS_PASS
"$BT/apksigner" sign \
  --ks "$KS" --ks-key-alias "$KS_ALIAS" \
  --ks-pass env:KS_PASS --key-pass env:KS_PASS \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$OUT" "$BUILD/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT"
echo "DONE: $OUT"
ls -l "$OUT"
