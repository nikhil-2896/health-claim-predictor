package com.claimpredictor.security;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicLong;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import com.claimpredictor.dto.LoginRequest;
import com.claimpredictor.dto.RuleSetDto;
import com.claimpredictor.service.JwtService;

import jakarta.validation.Validation;
import jakarta.validation.Validator;

class SecurityHardeningTest {

    private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

    @Test
    void rateLimiterBlocksAfterLimitAndResetsAfterWindow() {
        AtomicLong now = new AtomicLong(1_000_000L);
        RateLimiter limiter = new RateLimiter(3, Duration.ofSeconds(60), now::get);

        assertEquals(0, limiter.tryAcquire("ip:1"));
        assertEquals(0, limiter.tryAcquire("ip:1"));
        assertEquals(0, limiter.tryAcquire("ip:1"));
        assertTrue(limiter.tryAcquire("ip:1") > 0);
        assertEquals(0, limiter.tryAcquire("ip:2"));

        now.addAndGet(61_000L);
        assertEquals(0, limiter.tryAcquire("ip:1"));
    }

    @Test
    void authRateLimitFilterBlocksLoginBruteForceEvenWithSpoofedForwardedFor() throws Exception {
        AuthRateLimitFilter filter = new AuthRateLimitFilter();
        for (int i = 0; i < 10; i++) {
            MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/auth/login");
            req.setRemoteAddr("203.0.113.10");
            req.addHeader("X-Forwarded-For", "10.0.0." + i);
            MockHttpServletResponse res = new MockHttpServletResponse();
            filter.doFilter(req, res, new MockFilterChain());
            assertEquals(200, res.getStatus());
        }

        MockHttpServletRequest blocked = new MockHttpServletRequest("POST", "/api/auth/login");
        blocked.setRemoteAddr("203.0.113.10");
        blocked.addHeader("X-Forwarded-For", "10.0.0.99");
        MockHttpServletResponse blockedRes = new MockHttpServletResponse();
        filter.doFilter(blocked, blockedRes, new MockFilterChain());
        assertEquals(429, blockedRes.getStatus());
        assertTrue(blockedRes.getHeader("Retry-After") != null);
    }

    @Test
    void jwtServiceGeneratesEphemeralKeyWhenUnsetAndRejectsShortKeys() {
        JwtService ephemeral = new JwtService("", 60);
        String token = ephemeral.generateToken("user@example.com");
        assertEquals("user@example.com", ephemeral.extractEmail(token).orElseThrow());

        assertThrows(IllegalStateException.class, () -> new JwtService("too-short-secret", 60));

        JwtService configured = new JwtService("0123456789abcdef0123456789abcdef", 60);
        String signed = configured.generateToken("a@b.com");
        assertEquals("a@b.com", configured.extractEmail(signed).orElseThrow());
        assertTrue(ephemeral.extractEmail(signed).isEmpty());
    }

    @Test
    void validationRejectsNegativeSubLimitsAndOversizedLoginPasswords() {
        RuleSetDto badRules = new RuleSetDto(
                new BigDecimal("500000"), null, null, BigDecimal.TEN, 30,
                Map.of("cataract", -1), Map.of("cataract", new BigDecimal("-100")),
                Set.of(), Map.of());
        assertFalse(validator.validate(badRules).isEmpty());

        LoginRequest longPassword = new LoginRequest("a@b.com", "x".repeat(73));
        assertFalse(validator.validate(longPassword).isEmpty());
    }
}
