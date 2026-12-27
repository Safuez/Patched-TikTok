#!/bin/bash
# DeRevanced TikTok build
source ./src/build/utils.sh

derevanced_dl(){
	morphe_requirements "RookieEnough/De-ReVanced"
}

10() {
	derevanced_dl
	get_patches_key "tiktok-derevanced"
	get_apk "com.zhiliaoapp.musically" "tiktok" "apk" "arm64-v8a + armeabi-v7a" "nodpi" || exit 1
	patch "tiktok" "derevanced"
	get_patches_key "tiktok-derevanced"
	get_apk "com.ss.android.ugc.trill" "tiktok-asia" "apk" "arm64-v8a + armeabi-v7a" "nodpi" || exit 1
	patch "tiktok-asia" "derevanced"
}

case "$1" in
	10)
		10
		;;
esac
