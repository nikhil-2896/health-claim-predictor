package com.claimpredictor.client;

import java.nio.file.Path;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import com.claimpredictor.dto.AiAnalysisResponse;
import com.claimpredictor.exception.AiServiceException;

@Component
public class AiServiceClient {

    private final RestClient restClient;

    public AiServiceClient(@Qualifier("aiRestClient") RestClient restClient) {
        this.restClient = restClient;
    }

    /** Sends the stored PDF to the Python service. The error messages are safe to show to users. */
    public AiAnalysisResponse analyzePolicy(Path pdf) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new FileSystemResource(pdf));
        try {
            AiAnalysisResponse response = restClient.post()
                    .uri("/analyze-policy")
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(body)
                    .retrieve()
                    .body(AiAnalysisResponse.class);
            if (response == null) {
                throw new AiServiceException("AI service returned an empty response");
            }
            return response;
        } catch (RestClientResponseException e) {
            throw new AiServiceException("AI service returned HTTP " + e.getStatusCode().value(), e);
        } catch (RestClientException e) {
            throw new AiServiceException("AI service is unreachable or timed out", e);
        }
    }
}