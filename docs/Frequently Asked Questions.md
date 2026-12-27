# Frequently Asked Questions

### Which TikTok build is available?

This repository builds one stable TikTok APK using the latest published
[HushFeed patch release](https://github.com/SysAdminDoc/HushFeed/releases/latest).
The latest release supports TikTok package `com.zhiliaoapp.musically`. HushFeed
v0.90.0 supports TikTok 48.3.3.

### How do I add a custom TikTok patch selection?

Edit the files under `src/patches/tiktok-hushfeed/` to include or exclude
patches from HushFeed. The build always downloads the latest stable HushFeed
patch bundle.
