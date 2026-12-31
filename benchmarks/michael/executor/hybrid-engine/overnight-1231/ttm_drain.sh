#!/bin/bash
# Release the TTM page pool (freed GPU pages kept for reuse; up to ttm.pages_limit, ~62.5 GiB here) that drop_caches does not
# free and MemAvailable does not count, so the next engine memory fit sees real free memory. Debugfs shrinker reads only.
sudo -n bash -c "for i in \$(seq 40000); do n=\$(cat /sys/kernel/debug/ttm/page_pool_shrink); case \$n in 0/*) break;; esac; done"
sudo -n cat /sys/kernel/debug/ttm/page_pool | grep total
