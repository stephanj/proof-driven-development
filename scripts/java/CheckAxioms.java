// Java version of scripts/check-axioms.py. Run from the project root:
//   lean verification/TicketCapacity.lean | java scripts/java/CheckAxioms.java
// Requires every traced theorem to use only allowed axioms.
// Keep both versions the same: scripts/compare-checks.sh fails when they disagree.

import java.util.regex.MatchResult;
import java.util.regex.Pattern;

static final Set<String> ALLOWED = Set.of("propext", "Quot.sound", "Classical.choice");

void main() throws IOException {
    String output = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
    IO.print(output);

    var used = new TreeMap<String, Set<String>>();
    for (MatchResult m : find("^'([^']+)' does not depend on any axioms", output)) {
        used.put(m.group(1), new TreeSet<>());
    }
    for (MatchResult m : find("^'([^']+)' depends on axioms: \\[([^\\]]*)\\]", output)) {
        var axioms = used.computeIfAbsent(m.group(1), _ -> new TreeSet<>());
        for (String axiom : m.group(2).split(",")) {
            axioms.add(axiom.strip());
        }
    }

    // The traceability file uses no quoted fields; the lean_theorem column lists names separated by ';'.
    var rows = Files.readAllLines(Path.of("verification/traceability.csv"));
    int column = List.of(rows.getFirst().split(",")).indexOf("lean_theorem");
    var required = new TreeSet<String>();
    for (String row : rows.subList(1, rows.size())) {
        required.addAll(List.of(row.split(",")[column].split(";")));
    }
    required.remove("NOT_PROVED");

    var problems = new ArrayList<String>();
    for (String name : required) {
        if (!used.containsKey(name)) {
            problems.add("No axiom report for required theorem " + name);
        }
    }
    used.forEach((name, axioms) -> {
        axioms.removeAll(ALLOWED);
        if (!axioms.isEmpty()) {
            problems.add(name + " uses unapproved axioms: " + String.join(", ", axioms));
        }
    });
    problems.forEach(problem -> System.err.println("REJECTED: " + problem));
    if (!problems.isEmpty() || required.isEmpty()) {
        System.exit(1);
    }
}

List<MatchResult> find(String pattern, String text) {
    return Pattern.compile(pattern, Pattern.MULTILINE).matcher(text).results().toList();
}
