package com.claimpredictor.security;

import java.io.IOException;
import java.time.Duration;

import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.web.filter.OncePerRequestFilter;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Protects /api/auth/login and /api/auth/register against credential stuffing and signup spam.
 * Uses remoteAddr directly so callers cannot spoof X-Forwarded-For to bypass the limit.
 */
public class AuthRateLimitFilter extends OncePerRequestFilter {

    private final RateLimiter loginLimiter;
    private final RateLimiter registerLimiter;

    public AuthRateLimitFilter() {
        this(new RateLimiter(10, Duration.ofMinutes(1)), new RateLimiter(5, Duration.ofMinutes(1)));
    }

    AuthRateLimitFilter(RateLimiter loginLimiter, RateLimiter registerLimiter) {
        this.loginLimiter = loginLimiter;
        this.registerLimiter = registerLimiter;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        if (HttpMethod.POST.matches(request.getMethod())) {
            String path = request.getRequestURI();
            RateLimiter limiter = switch (path) {
                case "/api/auth/login" -> loginLimiter;
                case "/api/auth/register" -> registerLimiter;
                default -> null;
            };
            if (limiter != null) {
                String client = request.getRemoteAddr() == null ? "unknown" : request.getRemoteAddr();
                long retryAfter = limiter.tryAcquire(path + ":" + client);
                if (retryAfter > 0) {
                    response.setStatus(HttpStatus.TOO_MANY_REQUESTS.value());
                    response.setHeader("Retry-After", String.valueOf(retryAfter));
                    response.setContentType("application/json");
                    response.getWriter().write(
                            "{\"status\":429,\"message\":\"Too many authentication attempts. Try again in "
                                    + retryAfter + " seconds.\",\"details\":[]}");
                    return;
                }
            }
        }
        chain.doFilter(request, response);
    }
}
