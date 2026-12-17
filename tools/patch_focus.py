#!/usr/bin/env python3
# Patch MainActivity for audio focus (mutual exclusion with other players).
# Idempotent: if already patched, it does nothing.
import io
import sys

P = "app/src/main/java/com/local/lxplayer/MainActivity.java"

src = io.open(P, encoding="utf-8").read()

if "AudioFocus.init(this);" in src:
    print("already patched")
    sys.exit(0)


def rep(old, new, count):
    global src
    n = src.count(old)
    if n != count:
        print("FAIL: expect %d occurrence(s), got %d for: %r" % (count, n, old[:60]))
        sys.exit(1)
    src = src.replace(old, new)


# 1. field
rep("    private int cur = -1;\n",
    "    private int cur = -1;\n    private boolean duckResume = false;\n", 1)

# 2. init in onCreate
rep("        inst = this;\n",
    "        inst = this;\n        AudioFocus.init(this);\n", 1)

# 3. request focus before each start (startUri + startUrl)
rep("                    attachEq();\n                    m.start();\n",
    "                    attachEq();\n                    AudioFocus.request();\n                    m.start();\n", 2)

# 4. manual pause: give focus back
rep("                mp.pause();\n",
    "                AudioFocus.abandon();\n                mp.pause();\n", 1)

# 5. manual resume: take focus again
rep("                mp.start();\n",
    "                AudioFocus.request();\n                mp.start();\n", 1)

# 6. stopPlayer: release focus
rep("    private void stopPlayer() {\n",
    "    private void stopPlayer() {\n        AudioFocus.abandon();\n", 1)

# 7. focus callbacks
HOOK = (
    "    private void focusPause() {\n"
    "        try {\n"
    "            if (mp != null && mp.isPlaying()) {\n"
    "                duckResume = true;\n"
    "                mp.pause();\n"
    "                playBtn.setText(\"\\u25b6  \\u7ee7\\u7eed\");\n"
    "            }\n"
    "        } catch (Throwable ignored) {}\n"
    "    }\n"
    "\n"
    "    private void focusResume() {\n"
    "        if (!duckResume) return;\n"
    "        duckResume = false;\n"
    "        try {\n"
    "            if (mp != null && !mp.isPlaying()) {\n"
    "                AudioFocus.request();\n"
    "                mp.start();\n"
    "                playBtn.setText(\"\\u23f8  \\u6682\\u505c\");\n"
    "            }\n"
    "        } catch (Throwable ignored) {}\n"
    "    }\n"
    "\n"
    "    public static void sFocusPause() {\n"
    "        if (inst != null) inst.focusPause();\n"
    "    }\n"
    "\n"
    "    public static void sFocusResume() {\n"
    "        if (inst != null) inst.focusResume();\n"
    "    }\n"
    "\n"
)
rep("    private void next() {\n", HOOK + "    private void next() {\n", 1)

io.open(P, "w", encoding="utf-8").write(src)
print("patched OK")
