[app]
title= My Android App
package.name= myapp
package.domain= org.Max
source.dir= .
source.include_exts= py,kv,png,jpg
# icon.filename = %(source.dir)s/assets/icon.png
source.exclude_dirs= __pycache__,bin
version= 0.1.0
orientation= portrait

requirements= python3,kivy==2.3.1,kivymd==2.0.0,pillow,materialyoucolor==3.0.4,materialshapes,pycairo,exceptiongroup,asyncgui,asynckivy==0.6.4,android

p4a.branch= develop
android.api=36
android.ndk=29
android.archs= arm64-v8a
android.accept_sdk_license=True