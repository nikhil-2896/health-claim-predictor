package com.claimpredictor.mapping;

import java.util.List;

import com.claimpredictor.engine.RuleSet;

/** The engine's RuleSet for one claim, plus plain-language notes about rules that were not applied. */
public record MappedRules(RuleSet ruleSet, boolean treatmentMatched, List<String> notes) {
}