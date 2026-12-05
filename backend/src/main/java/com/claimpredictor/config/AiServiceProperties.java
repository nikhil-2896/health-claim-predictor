package com.claimpredictor.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app.ai")
public record AiServiceProperties(
        String baseUrl,
        String apiKey,
        int connectTimeoutSeconds,
        int readTimeoutSeconds,
        int staleAfterMinutes) {
}
