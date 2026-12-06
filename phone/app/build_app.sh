#!/usr/bin/env bash
# Build the CoastEye APK and install it on the phone.
#   ./build_app.sh                       # uses the model already in src/main/assets/model.tflite
#   ./build_app.sh ../models/final_int8.tflite   # copy another model in first
# Needs the tools in ~/android-tools (JDK 17, Android SDK, Gradle), see ../README.md.
set -euo pipefail
cd "$(dirname "$0")"
T=~/android-tools
export JAVA_HOME=$(ls -d $T/jdk-17*)
export ANDROID_HOME=$T/sdk
echo "sdk.dir=$ANDROID_HOME" > local.properties
if [ $# -ge 1 ]; then cp "$1" src/main/assets/model.tflite; echo "model: $1"; fi
$T/gradle-*/bin/gradle --no-daemon -q assembleDebug
APK=build/outputs/apk/debug/coasteye-debug.apk
ls -la $APK
ADB=../tools/platform-tools/adb
if $ADB get-state >/dev/null 2>&1; then
  $ADB install -r $APK && $ADB shell am start -n tn.greenathon.coasteye/.MainActivity
else
  echo "Phone not connected: install later with  $ADB install -r $APK"
fi
