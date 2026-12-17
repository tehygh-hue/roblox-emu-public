#!/bin/bash
set -x
sudo apt-get update -qq
sudo apt-get install -y -qq openvpn openvpn-systemd-resolved ffmpeg tesseract-ocr zbar-tools imagemagick > /tmp/apt.log 2>&1; tail -3 /tmp/apt.log
export PATH=$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH
export ANDROID_SDK_ROOT=$ANDROID_HOME
sudo chown -R $USER $ANDROID_HOME || true
yes | sdkmanager --licenses > /dev/null 2>&1 || true
sdkmanager --install 'emulator' 'build-tools;34.0.0' 'system-images;android-31;google_apis_playstore;x86_64' > /tmp/sdk.log 2>&1; tail -5 /tmp/sdk.log
sudo chmod 666 /dev/kvm || true
emulator -accel-check || true
mkdir -p $HOME/.android/avd/t34.avd
cat > $HOME/.android/avd/t34.ini <<EOF
avd.ini.encoding=UTF-8
path=$HOME/.android/avd/t34.avd
path.rel=avd/t34.avd
target=android-31
EOF
cat > $HOME/.android/avd/t34.avd/config.ini <<EOF
AvdId=t34
avd.ini.displayname=t34
abi.type=x86_64
hw.cpu.arch=x86_64
hw.cpu.ncore=4
hw.ramSize=6144
vm.heapSize=1024
hw.lcd.width=720
hw.lcd.height=1280
hw.lcd.density=320
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
hw.keyboard=yes
hw.audioInput=no
hw.audioOutput=no
disk.dataPartition.size=8192M
image.sysdir.1=system-images/android-31/google_apis_playstore/x86_64/
tag.id=google_apis_playstore
tag.display=Google APIs
PlayStore.enabled=true
showDeviceFrame=no
EOF
emulator -list-avds
nohup emulator -avd t34 -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics -gpu swiftshader_indirect -camera-back none -camera-front none > /tmp/emu.log 2>&1 &
b=''
for i in $(seq 1 90); do b=$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r'); echo "boot $i $b"; if [ "$b" = '1' ]; then break; fi; sleep 10; done
echo "bootresult $b"
if [ "$b" != '1' ]; then tail -40 /tmp/emu.log; exit 1; fi
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb shell svc power stayon true
git fetch --unshallow -q; git show 32583eb:apk.py > /tmp/apk-orig.py && python3 /tmp/apk-orig.py; echo APK_RC=$?
adb shell pm list packages | grep roblox || true
python3 vpn.py; echo VPN_RC=$?
curl -s --max-time 8 http://ip-api.com/json; echo
adb shell monkey -p com.roblox.client -c android.intent.category.LAUNCHER 1
sleep 35
python3 qs.py > /tmp/qs.log 2>&1 &
python3 ctl.py
