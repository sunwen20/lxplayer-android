# -*- coding: utf-8 -*-
# v48: rename app to Yun Yao.
#  - build.gradle resValue app_name escape sequence
#  - Java notification title / boot-start tips / source-converter comment
# Kept pure ASCII: Chinese literals are built from \uXXXX escapes.
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
GRADLE = ROOT / 'app/build.gradle'
JAVA_DIR = ROOT / 'app/src/main/java/com/local/lxplayer'

OLD_CN = chr(0x58f0) + chr(0x5c7f)   # old app name
NEW_CN = chr(0x4e91) + chr(0x7476)   # new app name
OLD_GRADLE = r'\u58f0\u5c7f'
NEW_GRADLE = r'\u4e91\u7476'


def patch_gradle():
    src = io.open(GRADLE, encoding='utf-8').read()
    if NEW_GRADLE in src:
        print('gradle already renamed')
        return
    if OLD_GRADLE not in src:
        raise SystemExit('MISSING gradle app_name escape')
    src = src.replace(OLD_GRADLE, NEW_GRADLE)
    io.open(GRADLE, 'w', encoding='utf-8', newline='\n').write(src)
    print('patched gradle app_name')


def patch_java_file(path):
    src = io.open(path, encoding='utf-8').read()
    if NEW_CN not in src and NEW_GRADLE not in src:
        if OLD_CN not in src and OLD_GRADLE not in src:
            print('no name hit:', path.name)
            return
    src = src.replace(OLD_GRADLE, NEW_GRADLE)
    src = src.replace(OLD_CN, NEW_CN)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(src)
    print('patched java:', path.name)


def main():
    patch_gradle()
    for name in ('IslandService.java', 'MainActivity.java', 'SourceConverter.java'):
        patch_java_file(JAVA_DIR / name)


if __name__ == '__main__':
    main()
