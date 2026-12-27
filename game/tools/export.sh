#!/bin/bash
# signed release build. needs ZARBA_KEY (keystore file) and ZARBA_PASS_FILE (text file with its password)
cd "$(dirname "$0")/.."; export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$ZARBA_KEY" GODOT_ANDROID_KEYSTORE_RELEASE_USER=zarba GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="$(cat "$ZARBA_PASS_FILE")"
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS; timeout 280 godot --headless --export-release Android "${1:-zarba.apk}" 2>&1 | grep -E 'ERROR|WARNING|DONE.*export' | grep -vE '5037|daemon' | head -12; ls -la "${1:-zarba.apk}"
