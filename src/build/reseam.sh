#!/bin/bash
# Reseam TikTok build
source ./src/build/utils.sh

Reseam_dl(){
	dl_patch_release "Reseam/patches"
	dl_gh "reseam" "Reseam" "latest"
}

3() {
	Reseam_dl
	get_patches_key "tiktok-reseam"
	get_apk "com.zhiliaoapp.musically" "tiktok" "apk" "arm64-v8a + armeabi-v7a" "nodpi" || exit 1
	patch "tiktok" "reseam"
}

case "$1" in
	3)
		3
		;;
esac
