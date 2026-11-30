package com.claimpredictor.security;

/** The logged-in user, available in controllers via @AuthenticationPrincipal. */
public record AuthUser(Long id, String email) {
}