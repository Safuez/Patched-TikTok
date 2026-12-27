#!/bin/bash
source ./src/build/utils.sh

morphe_requirements "SysAdminDoc/HushFeed"
get_patches_key "tiktok-hushfeed"
get_apk "com.zhiliaoapp.musically" "tiktok" "apk" || exit 1
patch "tiktok" "hushfeed"
