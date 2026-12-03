[app]
title = Doodh Hisab
package.name = doodhhisab
package.domain = org.village
source.dir = .
source.include_exts = py,png,jpg,ttf
version = 0.1
requirements = python3,kivy==2.3.0
orientation = portrait
icon.filename = %(source.dir)s/icon.png
fullscreen = 0
android.api = 34
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
