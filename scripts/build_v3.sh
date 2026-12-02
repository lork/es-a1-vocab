#!/bin/bash
set -e
BT=/tmp/es_apk/toolchain/bt/android-15
JDK=/tmp/es_apk/toolchain/jdk/amazon-corretto-17.jdk/Contents/Home
PLAT=/tmp/es_apk/toolchain/platform/android-35
PROJ=/tmp/es_apk/project
BUILD=/tmp/es_apk/build
APP="$(cd "$(dirname "$0")/.." && pwd)"
KS="/Users/lork/WorkBuddy/2026-12-01-11-21-18/西语A1-签名密钥.keystore"
OUT="$APP/西班牙语A1单词本.apk"
export JAVA_HOME="$JDK"
export PATH="$JDK/bin:$PATH"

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
"$JDK/bin/javac" -source 8 -target 8 -encoding UTF-8 \
  -classpath "$PLAT/android.jar" -d "$BUILD/classes" \
  "$PROJ/src/com/buddy/esa1vocab/MainActivity.java" 2>&1 | grep -v "^warning:" || true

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
"$BT/apksigner" sign \
  --ks "$KS" --ks-key-alias esa1 \
  --ks-pass pass:esa1vocab2026 --key-pass pass:esa1vocab2026 \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$OUT" "$BUILD/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT"
echo "DONE: $OUT"
ls -l "$OUT"
