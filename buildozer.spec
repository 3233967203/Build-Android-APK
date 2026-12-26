# ==============================================================================
# buildozer.spec  ——  生日快乐 APK 编译配置
# 关键修复：
#   1) 删掉已弃用的 android.sdk（新版会报警告并被忽略）
#   2) 用 android.sdk_path 直接指向 GitHub runner 自带的完整 Android SDK
#      （buildozer 自己下的 SDK 结构残缺，没有 sdkmanager，会报错）
#   3) android.build_tools_version = 33.0.2（防止自动下 38.0.0rc2 预览版失败）
#   4) android.ndk = 25b（稳定版）
# ==============================================================================

[app]

# 应用标题（手机桌面显示的名字）
title = 生日快乐

# 包名（反向域名格式，两段以上，只能用小写字母和数字）
package.name = birthdayapp
package.domain = org.example

# 源码：主程序文件名 + 所在目录（. 表示仓库根目录）
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,mp3,ico

# 版本（只用固定 version，不能再写 version.regex，否则冲突报错）
version = 1.0

# 依赖：kivy 必备；Cython 锁定 <3 避免与 buildozer 不兼容
requirements = python3,kivy,Cython<3

# 竖屏
orientation = portrait

# 安卓权限（播放声音不需要额外权限；如需联网/存储可在此加）
# android.permissions = INTERNET

# 全屏
fullscreen = 0

# Android 最低/目标 API（不再写 android.sdk，已弃用）
android.minapi = 21
android.api = 33

# 启动画面（关掉省事）
presplash.filename =
icon.filename =

# 日志级别
log_level = 2

# ==============================================================================
[buildozer]

# 日志
log_level = 2
warn_on_root = 1

# ---- 关键：直接用系统自带完整 SDK，别让 buildozer 自己下残缺版 ----
android.sdk_path = /usr/local/lib/android/sdk

# ---- 固定工具版本，避免自动拉预览版导致编译失败 ----
android.ndk = 25b
android.build_tools_version = 33.0.2
android.api = 33
android.minapi = 21

# 不清理缓存（加速重复编译）
# build_dir = .buildozer
# cache_dir = .buildozer/cache
