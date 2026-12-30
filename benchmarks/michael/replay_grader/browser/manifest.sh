#!/bin/sh
# Deterministic content manifest of the grader image filesystem: path, mode, size and sha256 of every regular
# file and symlink target, excluding volatile build-time paths (logs, caches, apt lists, timestamps).
cd / && find . -xdev \( -path ./proc -o -path ./sys -o -path ./dev -o -path ./tmp -o -path ./work -o -path ./var/log \
  -o -path ./var/cache -o -path ./var/lib/apt -o -path ./run -o -path ./etc/hostname -o -path ./etc/hosts \
  -o -path ./etc/resolv.conf -o -path ./etc/mtab -o -name '*-old' -o -path './var/lib/dpkg/info/*.list' \
  -o -path './usr/share/fonts/*/.uuid' -o -name 'fonts.cache-*' -o -name '*.cache-9' \) -prune -o \
  \( -type f -printf 'f %p %m %s ' -exec sha256sum {} \; \) -o \( -type l -printf 'l %p %l\n' \) | sed 's/  \.\/.*$//' | LC_ALL=C sort | sha256sum | cut -c1-64
