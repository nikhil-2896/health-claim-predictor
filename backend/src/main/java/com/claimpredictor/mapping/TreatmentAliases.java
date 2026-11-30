package com.claimpredictor.mapping;

import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Turns the free-text key of a rule ("hypertension, heart disease and related complications")
 * into the short names a user can pick ("hypertension", "heart disease").
 * Deliberately simple and deterministic: the user picks from the list this produces, so there
 * is no fuzzy matching on a money decision.
 */
public final class TreatmentAliases {

    private static final Pattern CUT_AT_EXCEPTION = Pattern.compile("\\b(?:unless|except|provided|whichever)\\b.*$");
    private static final Pattern SEPARATORS =
            Pattern.compile("\\s*(?:,|;|/|&|\\band\\b|\\bor\\b|\\bincluding\\b|\\blike\\b)\\s*");
    private static final Pattern LEADING = Pattern.compile(
            "^(?:(?:any|all)\\s+(?:types?|kinds?|forms?)\\s+of\\s+"
                    + "|(?:treatment|surgery|operations?)\\s+(?:of|for|on|to correct)\\s+"
                    + "|(?:the|any|all)\\s+)");
    private static final Pattern TRAILING = Pattern.compile("\\s+(?:treatments?|surgery|expenses|disorders)$");
    private static final Pattern EDGES = Pattern.compile("^[^a-z0-9]+|[^a-z0-9]+$");
    private static final Pattern EXPENSE_CATEGORY =
            Pattern.compile("\\b(?:room|board|nursing|fees?|practitioner|surgeon|consultants?)\\b");
    private static final Set<String> STOP = Set.of(
            "surgery", "treatment", "treatments", "expenses", "complications", "disorders", "disease",
            "diseases", "illness", "etc", "other", "others", "internal", "external", "kind", "medical",
            "procedure", "procedures");

    private TreatmentAliases() {
    }

    public static String normalize(String text) {
        return text == null ? "" : text.toLowerCase(Locale.ROOT).trim().replaceAll("\\s+", " ");
    }

    public static Set<String> of(String key) {
        Set<String> aliases = new LinkedHashSet<>();
        String text = CUT_AT_EXCEPTION.matcher(normalize(key)).replaceAll("").trim();
        for (String raw : SEPARATORS.split(text)) {
            String part = clean(raw);
            if (isUsable(part)) {
                aliases.add(part);
            }
        }
        return aliases;
    }

    /** Limits on expense heads (room, doctor fees) apply to every claim, not to one treatment. */
    public static boolean isExpenseCategory(String key) {
        return key != null && EXPENSE_CATEGORY.matcher(normalize(key)).find();
    }

    private static String clean(String raw) {
        String s = EDGES.matcher(raw).replaceAll("");
        String previous;
        do {
            previous = s;
            s = LEADING.matcher(s).replaceFirst("");
            s = TRAILING.matcher(s).replaceFirst("");
        } while (!s.equals(previous));
        return EDGES.matcher(s).replaceAll("");
    }

    private static boolean isUsable(String part) {
        return part.length() >= 3
                && part.length() <= 80
                && !STOP.contains(part)
                && !part.startsWith("related ")
                && !part.startsWith("its related");
    }
}