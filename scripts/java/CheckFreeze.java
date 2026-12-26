// Java version of scripts/check-freeze.py. Run from the project root:
//   java scripts/java/CheckFreeze.java [--approve]
// Compares specifications, contracts, theorem statements and gates with the approved baseline.
// --approve rewrites the baseline. It is a human action: see AGENTS.md.
// Keep both versions the same: scripts/compare-checks.sh fails when they disagree.

import java.security.MessageDigest;
import java.util.regex.MatchResult;
import java.util.regex.Pattern;

static final int FLAGS = Pattern.UNICODE_CHARACTER_CLASS | Pattern.UNIX_LINES;
static final Path ROOT = Path.of("");
static final Path BASELINE = Path.of("verification/approved-baseline.json");
static final Path LEAN = Path.of("verification/TicketCapacity.lean");
static final List<String> FROZEN_FILES = List.of("docs/SPEC.md", "verification/traceability.csv",
        "verification/TicketCapacityOracle.lean", "config/checkstyle.xml", "pom.xml", "lean-toolchain");
static final List<String> FROZEN_DIRS = List.of("scripts", ".github");
// JML that skips or assumes instead of proving. Never allowed, even with --approve.
static final Pattern JML_ESCAPES = Pattern.compile("\\b(skipesc|assume|axiom|nowarn|SkipEsc|NoWarn)\\b", FLAGS);
// Lean text that can bypass or redefine what a proof means.
static final Pattern LEAN_ESCAPES = Pattern.compile("""
        \\b(sorry|admit|axiom|native_decide|unsafe|run_cmd|run_tac|run_elab|run_meta|\
        macro|macro_rules|syntax|notation|elab|elab_rules|infix[lr]?|prefix|postfix|\
        set_option|implemented_by|extern|initialize|by_elab|instance|attribute)\\b\
        |#eval|debug\\.|@\\[|\\"\
        """, FLAGS);
// Commands that, indented inside a proof body, could change the theorems after it.
static final Pattern LEAN_COMMANDS = Pattern.compile("""
        \\b(variable|include|omit|namespace|section|end|open|export|universe|import|\
        theorem|lemma|def|abbrev|opaque|structure|class|inductive|mutual|deriving|\
        example|local|scoped)\\b|#\
        """, FLAGS);
static final Pattern LEAN_COMMENT = Pattern.compile("/-.*?-/|--[^\\n]*", FLAGS | Pattern.DOTALL);
// Plain version numbers may change, so a dependency upgrade is judged by the other gates and a reviewer.
static final Pattern POM_VERSION = Pattern.compile("(?<=<version>)\\d+(?:\\.\\d+)*(?=</version>)", FLAGS);
static final Pattern ACTION_VERSION = Pattern.compile("(?<=@)v\\d+(?:\\.\\d+)*(?=\\s*$)", FLAGS | Pattern.MULTILINE);
static final Pattern JAVA_TOKEN = Pattern.compile("""
        \\"\\"\\"(?:\\\\.|[^\\\\])*?\\"\\"\\"|\\"(?:\\\\.|[^\\"\\\\\\n])*\\"|'(?:\\\\.|[^'\\\\\\n])*'\
        |/\\*.*?\\*/|//[^\\n]*\
        """, FLAGS | Pattern.DOTALL);
static final Pattern JML_START = Pattern.compile("(?:/\\*|//)(?:[+-]\\w+)*@", FLAGS);
static final Pattern SPACE = Pattern.compile("\\s+", FLAGS);

final List<String> errors = new ArrayList<>();

void main(String[] args) throws Exception {
    boolean approve = args.length == 1 && args[0].equals("--approve");
    if (args.length > 0 && !approve || !Files.exists(LEAN)) {
        System.err.println("Usage, from the project root: java scripts/java/CheckFreeze.java [--approve]");
        System.exit(2);
    }
    String found = current();
    if (!errors.isEmpty()) {
        errors.forEach(System.err::println);
        System.err.println("REJECTED: escape hatch found");
        System.exit(1);
    }
    if (approve) {
        Files.writeString(BASELINE, found);
        IO.println("Wrote " + BASELINE + "; review its diff before committing.");
        return;
    }
    String approved = Files.readString(BASELINE);
    if (!found.equals(approved)) {
        printDifferences(approved.lines().toList(), found.lines().toList());
        System.err.println("REJECTED: frozen content changed. A human must review and approve it.");
        System.exit(1);
    }
    IO.println("PASS: specification, contracts, theorem statements and gates match the approved baseline");
}

/** The baseline as JSON, byte for byte what the Python version writes. */
String current() throws Exception {
    var java = new ArrayList<String>();
    for (Path path : files("src/main/java")) {
        if (path.toString().endsWith(".java")) {
            var contracts = jmlContracts(path);
            if (!contracts.isEmpty()) {
                java.add("    " + json(path.toString()) + ": " + array(contracts, "    "));
            }
        }
    }
    for (Path path : files("")) {
        if (path.toString().endsWith(".jml")) {
            errors.add(path + ": external JML files override source contracts");
        }
    }
    var frozen = new ArrayList<Path>();
    FROZEN_FILES.forEach(name -> frozen.add(Path.of(name)));
    for (String directory : FROZEN_DIRS) {
        for (Path path : files(directory)) {
            if (!path.toString().contains("__pycache__") && !path.endsWith(".DS_Store")) {
                frozen.add(path);
            }
        }
    }
    frozen.sort(BY_PARTS);
    var hashes = new ArrayList<String>();
    for (Path path : frozen) {
        hashes.add("    " + json(path.toString()) + ": " + json(fingerprint(path)));
    }
    return "{\n  \"jml_contracts\": " + object(java) + ",\n  \"lean_statements\": "
            + array(leanStatements(), "  ") + ",\n  \"sha256\": " + object(hashes) + "\n}\n";
}

/** Each JML annotation, together with the declaration or statement it is attached to. */
List<String> jmlContracts(Path path) throws IOException {
    String source = Files.readString(path);
    if (source.contains("\\" + "u")) {
        errors.add(path + ": unicode escapes can hide annotations");
    }
    if (Pattern.compile("org\\s*\\.\\s*jmlspecs", FLAGS).matcher(source).find()) {
        errors.add(path + ": use JML comments, not org.jmlspecs annotations");
    }
    var contracts = new ArrayList<String>();
    for (MatchResult token : JAVA_TOKEN.matcher(source).results().toList()) {
        String annotation = token.group();
        if (!JML_START.matcher(annotation).lookingAt()) {
            continue;
        }
        if (JML_ESCAPES.matcher(annotation).find()) {
            errors.add(path + ": JML escape hatch: " + squash(annotation));
        }
        String rest = JAVA_TOKEN.matcher(source.substring(token.end())).replaceAll(" ");
        contracts.add(squash(annotation) + " => " + squash(rest.split("[{;]", 2)[0]));
    }
    return contracts;
}

/** The Lean file without comments and without the bodies of its theorems. */
List<String> leanStatements() throws IOException {
    String text = Files.readString(LEAN);
    if (LEAN_COMMENT.matcher(text).results().map(MatchResult::group)
            .anyMatch(c -> c.startsWith("/-") && c.indexOf("/-", 2) >= 0)) {
        errors.add(LEAN.getFileName() + ": nested block comments are not allowed");
    }
    String source = LEAN_COMMENT.matcher(text).replaceAll(" ");
    LEAN_ESCAPES.matcher(source).results()
            .forEach(m -> errors.add(LEAN.getFileName() + ": not allowed: " + m.group()));
    var statements = new ArrayList<String>();
    // A command starts in column 0; anything indented belongs to the command above it.
    for (String part : Pattern.compile("\\n(?=\\S)", FLAGS).split(source, -1)) {
        String command = squash(part);
        if (command.startsWith("theorem ")) {
            String[] halves = command.split(":=", 2);
            command = halves[0].strip();
            if (halves.length == 2) {
                LEAN_COMMANDS.matcher(halves[1]).results()
                        .forEach(m -> errors.add(LEAN.getFileName() + ": command inside a proof: " + m.group()));
            }
        }
        if (!command.isEmpty()) {
            statements.add(command);
        }
    }
    return statements;
}

/** SHA-256 of a frozen file, ignoring plain version numbers of dependencies and actions. */
String fingerprint(Path path) throws Exception {
    byte[] content = Files.readAllBytes(path);
    Pattern versions = path.endsWith("pom.xml") ? POM_VERSION
            : path.toString().endsWith(".yml") ? ACTION_VERSION : null;
    if (versions != null) {
        content = versions.matcher(Files.readString(path)).replaceAll("*").getBytes(StandardCharsets.UTF_8);
    }
    return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(content));
}

static final Comparator<Path> BY_PARTS = (a, b) -> {
    for (int i = 0; i < Math.min(a.getNameCount(), b.getNameCount()); i++) {
        int order = a.getName(i).toString().compareTo(b.getName(i).toString());
        if (order != 0) {
            return order;
        }
    }
    return Integer.compare(a.getNameCount(), b.getNameCount());
};

List<Path> files(String directory) throws IOException {
    try (var paths = Files.walk(ROOT.resolve(directory))) {
        return paths.filter(Files::isRegularFile).sorted(BY_PARTS).toList();
    }
}

String squash(String text) {
    return SPACE.matcher(text).replaceAll(" ").strip();
}

String json(String text) {
    var out = new StringBuilder("\"");
    for (char c : text.toCharArray()) {
        switch (c) {
            case '"' -> out.append("\\\"");
            case '\\' -> out.append("\\\\");
            case '\n' -> out.append("\\n");
            case '\r' -> out.append("\\r");
            case '\t' -> out.append("\\t");
            case '\b' -> out.append("\\b");
            case '\f' -> out.append("\\f");
            default -> out.append(c < ' ' ? "\\" + "u%04x".formatted((int) c) : String.valueOf(c));
        }
    }
    return out.append('"').toString();
}

String array(List<String> values, String indent) {
    return values.isEmpty() ? "[]" : values.stream().map(v -> indent + "  " + json(v))
            .collect(Collectors.joining(",\n", "[\n", "\n" + indent + "]"));
}

String object(List<String> entries) {
    return entries.isEmpty() ? "{}" : entries.stream().collect(Collectors.joining(",\n", "{\n", "\n  }"));
}

/** Lines only in the approved baseline (-) and only in the current state (+). */
void printDifferences(List<String> approved, List<String> found) {
    var before = new ArrayList<>(approved);
    found.forEach(before::remove);
    var after = new ArrayList<>(found);
    approved.forEach(after::remove);
    before.forEach(line -> System.err.println("-" + line));
    after.forEach(line -> System.err.println("+" + line));
}
