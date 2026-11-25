"""Count the messages in a Unity Player.log that carry a stack trace (warnings, errors, exceptions), by first line.

  python3 tools/log_messages.py PLAYER.LOG [...]
"""
import collections
import sys

for path in sys.argv[1:]:
    lines = open(path, errors='replace').read().splitlines()
    counts = collections.Counter()
    for i, line in enumerate(lines):
        if line.startswith('UnityEngine.StackTraceUtility:ExtractStackTrace') or line.startswith('UnityEngine.Debug:ExtractStackTraceNoAlloc'):
            j = i - 1
            while j > 0 and lines[j - 1].strip() and not lines[j - 1].startswith('(Filename'):
                j -= 1
            counts[lines[j][:200]] += 1
    print('==', path)
    for msg, n in counts.most_common(20):
        print('%5d  %s' % (n, msg))
