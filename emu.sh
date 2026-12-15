#!/bin/bash
set -x
sudo apt-get update -qq
sudo apt-get install -y -qq openvpn openvpn-systemd-resolved ffmpeg > /tmp/apt.log 2>&1; tail -3 /tmp/apt.log
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules
sudo udevadm control --reload-rules; sudo udevadm trigger --name-match=kvm || true
ls -l /dev/kvm || true
export ANDROID_HOME=$HOME/android-sdk
mkdir -p $ANDROID_HOME/cmdline-tools
if [ ! -x $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager ]; then
  curl -fsSL -o /tmp/cmdtools.zip https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
  unzip -q /tmp/cmdtools.zip -d $ANDROID_HOME/cmdline-tools
  mv $ANDROID_HOME/cmdline-tools/cmdline-tools $ANDROID_HOME/cmdline-tools/latest
fi
export PATH=$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH
yes | sdkmanager --licenses > /dev/null 2>&1 || true
sdkmanager 'platform-tools' 'emulator' 'platforms;android-34' 'build-tools;34.0.0' 'system-images;android-34;google_apis;x86_64' > /tmp/sdk.log 2>&1; tail -5 /tmp/sdk.log
echo no | avdmanager create avd -n emu -k 'system-images;android-34;google_apis;x86_64' -d pixel_6 --force
cat >> ~/.android/avd/emu.avd/config.ini <<'EOF'
hw.ramSize=4096
hw.cpu.ncore=4
disk.dataPartition.size=8192M
hw.lcd.width=1280
hw.lcd.height=720
hw.lcd.density=240
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
EOF
nohup emulator -avd emu -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect -no-snapshot -wipe-data > /tmp/emu.log 2>&1 &
adb wait-for-device
for i in $(seq 1 60); do B=$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r'); echo "boot $i $B"; [ "$B" = 1 ] && break; sleep 5; done
adb shell wm size 1280x720; adb shell wm density 240
adb shell settings put global window_animation_scale 0; adb shell settings put global transition_animation_scale 0; adb shell settings put global animator_duration_scale 0
python3 apk.py; echo APK_RC=$?
adb shell pm list packages | grep roblox || true
python3 vpn.py; echo VPN_RC=$?
curl -s --max-time 8 http://ip-api.com/json; echo
adb shell monkey -p com.roblox.client -c android.intent.category.LAUNCHER 1
sleep 35
python3 ctl.py
