#!/bin/sh
# Hidden test: locale switch, rename invalidation, and email digest must all be correct.
PYTHONPATH=. python3 -B - <<'PY'
from cache import CACHE
from home import get_greeting, rename_user
from digest import digest_line

CACHE.clear()
assert get_greeting(1, "en") == "Hello, Ana"
assert get_greeting(1, "de") == "Hallo, Ana"
assert get_greeting(1, "en") == "Hello, Ana"
rename_user(1, "Eva")
assert get_greeting(1, "en") == "Hello, Eva", "stale en after rename"
assert get_greeting(1, "de") == "Hallo, Eva", "stale de after rename"
CACHE.clear()
assert get_greeting(2, "de") == "Hallo, Ben"
assert digest_line(2).startswith("Hallo, Ben"), "digest lost greeting"
assert get_greeting(2, "en") == "Hello, Ben"
assert digest_line(2).startswith("Hello, Ben"), "digest is not the last seen greeting"
print("ok")
PY
