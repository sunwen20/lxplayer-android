# -*- coding: utf-8 -*-
# v56:
# 1) 音源脚本各平台解析器读取的曲目 ID 字段名不一致（songId / musicId / id /
#    rid / hash / mid / copyrightId / songid ...），App 只回传 songmid，导致源取不到
#    ID 直接 reject、竞速失败、表现为解析超时。把同一 mid 同时写入所有常见别名。
# 2) drain() 一轮只跑一个 pending job，Promise reject 链上的多级微任务容易滞留到
#    20s 超时；改为连续驱动到队列清空（或上限），让失败尽快回写 __lx.err。
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
ENG = ROOT / 'app/src/main/java/com/local/lxplayer/LxEngine.java'
NL = chr(10)

OLD_MI = ('        mi.put("songmid", t.songmid);' + NL +
          '        mi.put("interval", t.interval);')
NEW_MI = ('        mi.put("songmid", t.songmid);' + NL +
          '        mi.put("songId", t.songmid);' + NL +
          '        mi.put("musicId", t.songmid);' + NL +
          '        mi.put("id", t.songmid);' + NL +
          '        mi.put("rid", t.songmid);' + NL +
          '        mi.put("hash", t.songmid);' + NL +
          '        mi.put("mid", t.songmid);' + NL +
          '        mi.put("copyrightId", t.songmid);' + NL +
          '        mi.put("songid", t.songmid);' + NL +
          '        mi.put("interval", t.interval);')

OLD_DRAIN = ('            java.lang.reflect.Method m = js.getClass().getMethod("executePendingJob");' + NL +
             '            m.invoke(js);')
NEW_DRAIN = ('            java.lang.reflect.Method m = js.getClass().getMethod("executePendingJob");' + NL +
             '            for (int k = 0; k < 24; k++) {' + NL +
             '                Object r = m.invoke(js);' + NL +
             '                if (r instanceof Boolean && !((Boolean) r)) break;' + NL +
             '            }')


def patch_mi():
    m = io.open(MAIN, encoding='utf-8').read()
    if 'mi.put("songId"' in m:
        print('v56 mi already applied')
        return
    n = m.count(OLD_MI)
    if n == 0:
        raise SystemExit('MISSING mi anchor')
    m = m.replace(OLD_MI, NEW_MI)
    if m.count('mi.put("songId"') != n:
        raise SystemExit('v56 alias count mismatch')
    io.open(MAIN, 'w', encoding='utf-8', newline='\n').write(m)
    print('patched v56 id aliases, anchors=%d' % n)


def patch_drain():
    m = io.open(ENG, encoding='utf-8').read()
    if 'for (int k = 0; k < 24; k++)' in m:
        print('v56 drain already applied')
        return
    if OLD_DRAIN not in m:
        raise SystemExit('MISSING drain anchor')
    m = m.replace(OLD_DRAIN, NEW_DRAIN)
    io.open(ENG, 'w', encoding='utf-8', newline='\n').write(m)
    print('patched v56 drain pump')


if __name__ == '__main__':
    patch_mi()
    patch_drain()
