package com.claimpredictor.security;

import java.time.Duration;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.LongSupplier;

/**
 * Simple sliding-window rate limiter keyed by client IP or user ID.
 * Bounded size with periodic pruning prevents unbounded memory growth under key churn.
 */
public class RateLimiter {

    private static final int MAX_KEYS = 10_000;

    private final int maxRequests;
    private final long windowMillis;
    private final LongSupplier clock;
    private final ConcurrentHashMap<String, Deque<Long>> hits = new ConcurrentHashMap<>();

    public RateLimiter(int maxRequests, Duration window) {
        this(maxRequests, window, System::currentTimeMillis);
    }

    RateLimiter(int maxRequests, Duration window, LongSupplier clock) {
        this.maxRequests = maxRequests;
        this.windowMillis = window.toMillis();
        this.clock = clock;
    }

    /** Returns 0 if allowed, or seconds until the caller may retry if blocked. */
    public long tryAcquire(String key) {
        long now = clock.getAsLong();
        long cutoff = now - windowMillis;
        if (hits.size() > MAX_KEYS) {
            prune(cutoff);
        }

        Deque<Long> timestamps = hits.computeIfAbsent(key, k -> new ArrayDeque<>());
        synchronized (timestamps) {
            while (!timestamps.isEmpty() && timestamps.peekFirst() <= cutoff) {
                timestamps.pollFirst();
            }
            if (timestamps.size() >= maxRequests) {
                long oldest = timestamps.peekFirst();
                long waitMs = Math.max(1000L, (oldest + windowMillis) - now);
                return (waitMs + 999L) / 1000L;
            }
            timestamps.addLast(now);
            return 0;
        }
    }

    private void prune(long cutoff) {
        hits.entrySet().removeIf(entry -> {
            Deque<Long> q = entry.getValue();
            synchronized (q) {
                while (!q.isEmpty() && q.peekFirst() <= cutoff) {
                    q.pollFirst();
                }
                return q.isEmpty();
            }
        });
    }
}
