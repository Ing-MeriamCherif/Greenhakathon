#!/usr/bin/env bash
# Download the phone tools into phone/tools/ (not in git): adb (Android platform-tools) + LiteRT benchmark_model.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p tools; cd tools
curl -sSL --retry 5 -o platform-tools.zip https://dl.google.com/android/repository/platform-tools-latest-linux.zip
unzip -qo platform-tools.zip && rm platform-tools.zip
curl -sSL --retry 5 -o android_aarch64_benchmark_model \
  https://storage.googleapis.com/tensorflow-nightly-public/prod/tensorflow/release/lite/tools/nightly/latest/android_aarch64_benchmark_model
chmod +x android_aarch64_benchmark_model
./platform-tools/adb version | head -1 && echo "tools ready in $(pwd)"
