package com.claimpredictor.controller;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.security.AuthUser;
import com.claimpredictor.service.PolicyService;

@RestController
@RequestMapping("/api/policies")
public class PolicyController {

    private final PolicyService policyService;

    public PolicyController(PolicyService policyService) {
        this.policyService = policyService;
    }

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    public PolicyResponse upload(@AuthenticationPrincipal AuthUser user,
                                 @RequestParam("file") MultipartFile file,
                                 @RequestParam(value = "insurer", required = false) String insurer,
                                 @RequestParam(value = "productName", required = false) String productName) {
        return policyService.upload(user.id(), file, insurer, productName);
    }

    @GetMapping
    public List<PolicyResponse> list(@AuthenticationPrincipal AuthUser user) {
        return policyService.list(user.id());
    }

    @GetMapping("/{id}")
    public PolicyResponse get(@AuthenticationPrincipal AuthUser user, @PathVariable Long id) {
        return policyService.get(user.id(), id);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal AuthUser user, @PathVariable Long id) {
        policyService.delete(user.id(), id);
    }
}