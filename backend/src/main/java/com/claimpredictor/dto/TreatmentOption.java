package com.claimpredictor.dto;

import java.util.List;

/** One entry of the treatment dropdown; ruleTypes tells the UI what the policy says about it. */
public record TreatmentOption(String name, List<String> ruleTypes) {
}