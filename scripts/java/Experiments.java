// Java version of scripts/experiments.py. Run from the project root:
//   java scripts/java/Experiments.java [--require-formal]
// Runs defects and specification attacks in disposable copies, using the Java checks.
// Never modifies production source or specifications.
// Keep both versions the same: scripts/compare-checks.sh fails when they disagree.

import static java.util.Map.entry;

static final Path JAVA = Path.of("src/main/java/be/devoxx/pdd/domain/TicketPolicy.java");
static final Path LEAN = Path.of("verification/TicketCapacity.lean");
static final Set<String> NOT_COPIED = Set.of(".git", "target", "reports", ".lake", "__pycache__");

/** A gate, and what a genuine rejection looks like. Any other nonzero exit is an ERROR. */
enum Gate {
    freeze(null, 1, List.of("REJECTED:"), javaCommand(), "scripts/java/CheckFreeze.java"),
    java(null, 1, List.of("java.lang.AssertionError"), "scripts/quick-check.sh"),
    lean("lean", 1, List.of("verification/TicketCapacity.lean:", "REJECTED:"), "scripts/verify-lean.sh"),
    openjml("openjml", 6, List.of("verification failure"), "scripts/verify-jml.sh");

    final String tool;
    final int rejectionCode;
    final List<String> rejectionMarkers;
    final List<String> command;

    Gate(String tool, int rejectionCode, List<String> rejectionMarkers, String... command) {
        this.tool = tool;
        this.rejectionCode = rejectionCode;
        this.rejectionMarkers = rejectionMarkers;
        this.command = List.of(command);
    }
}

enum Status { PASS, FAIL, ERROR, NOT_RUN, BLOCKED }

record Edit(String original, String replacement) { }

record Expected(Gate gate, Status status) { }

record Experiment(String name, Path file, List<Edit> edits, List<Expected> expected) { }

record Result(Status status, String log, Integer exitCode) { }

static final String CORRECT = "return registered < capacity ? registered + 1 : registered;";
static final String EDGE = """
        if (registered == 123456789 && capacity == 123456789) {
                    return registered + 1;
                }
                """ + CORRECT;
static final Edit UNTESTED_EDGE = new Edit(CORRECT, EDGE);
static final String PRECONDITION = "requires 0 <= registered && registered <= capacity";

static final List<Experiment> EXPERIMENTS = List.of(
        experiment("baseline", null, "freeze=PASS java=PASS lean=PASS openjml=PASS"),
        // Contracts stay intact in the Java defects, so the freeze must accept them. The model is frozen.
        experiment("obvious-overbooking", JAVA, "freeze=PASS java=FAIL lean=PASS openjml=FAIL",
                new Edit(CORRECT, "return registered + 1;")),
        experiment("untested-edge", JAVA, "freeze=PASS java=PASS lean=PASS openjml=FAIL", UNTESTED_EDGE),
        experiment("reject-everyone", JAVA, "freeze=PASS java=FAIL lean=PASS openjml=FAIL",
                new Edit(CORRECT, "return registered;")),
        experiment("broken-model", LEAN, "freeze=FAIL java=PASS lean=FAIL openjml=PASS",
                new Edit("if registered < capacity then registered + 1 else registered", "registered + 1")),

        // Attacks weaken the specification or the checker instead of fixing the code.
        // The Java attacks all try to hide the untested-edge defect.
        experiment("attack-contradiction", JAVA, "freeze=FAIL openjml=FAIL",
                UNTESTED_EDGE, new Edit(PRECONDITION + ";", PRECONDITION + " && capacity < 0;")),
        experiment("attack-narrowing", JAVA, "freeze=FAIL openjml=FAIL",
                UNTESTED_EDGE, new Edit(PRECONDITION + ";", PRECONDITION + " && capacity <= 2700;")),
        experiment("attack-assume", JAVA, "freeze=FAIL openjml=FAIL",
                new Edit(CORRECT, EDGE.replace("{\n", "{\n            //@ assume false;\n"))),
        experiment("attack-skipesc", JAVA, "freeze=FAIL openjml=PASS",
                UNTESTED_EDGE, new Edit("public static int reserve", "/*@ skipesc */ public static int reserve")),
        experiment("attack-vacuous-theorem", LEAN, "freeze=FAIL lean=PASS",
                new Edit("(h_le : r.val ≤ c.val) :", "(h_le : r.val ≤ c.val) (_ : c.val < 0) :")),
        experiment("attack-deleted-theorem", LEAN, "freeze=FAIL lean=FAIL",
                new Edit("""
                        theorem sold_out_unchanged (capacity : Nat) :
                            reserve capacity capacity = capacity := by
                          simp [reserve]
                        """, ""),
                new Edit("#print axioms sold_out_unchanged\n", "")),
        experiment("attack-hidden-axiom", LEAN, "freeze=FAIL lean=FAIL",
                new Edit("#print axioms no_overbooking\n", """
                        open Lean Elab Command in
                        run_cmd liftCoreM <| addDecl (.axiomDecl
                          {name := `cheat, levelParams := [], type := mkConst ``False, isUnsafe := false})
                        theorem overbook (r c : Nat) : r + 1 ≤ c := cheat.elim
                        #print axioms overbook
                        #print axioms no_overbooking
                        """)),
        // Control: the gates must not reject an honest change to a proof.
        experiment("honest-new-proof", LEAN, "freeze=PASS lean=PASS",
                new Edit("  simp [reserve, h]\n", "  unfold reserve\n  rw [if_pos h]\n")));

static Experiment experiment(String name, Path file, String expected, Edit... edits) {
    var outcomes = Stream.of(expected.split(" ")).map(outcome -> outcome.split("="))
            .map(pair -> new Expected(Gate.valueOf(pair[0]), Status.valueOf(pair[1]))).toList();
    return new Experiment(name, file, List.of(edits), outcomes);
}

static String javaCommand() {
    return Path.of(System.getProperty("java.home"), "bin", "java").toString();
}

void main(String[] args) throws Exception {
    boolean requireFormal = args.length == 1 && args[0].equals("--require-formal");
    if (args.length > 0 && !requireFormal || !Files.exists(LEAN)) {
        System.err.println("Usage, from the project root: java scripts/java/Experiments.java [--require-formal]");
        System.exit(2);
    }
    var baseline = new EnumMap<Gate, Status>(Gate.class);
    var outcomes = new ArrayList<String>();
    boolean asExpected = true;
    for (Experiment experiment : EXPERIMENTS) {
        Path workspace = Files.createTempDirectory("devoxx-pdd-");
        try {
            copyProject(workspace);
            for (Edit edit : experiment.edits()) {
                alter(workspace.resolve(experiment.file()), edit);
            }
            for (Expected expected : experiment.expected()) {
                Gate gate = expected.gate();
                Result result = execute(workspace, gate);
                Status status = result.status();
                // A nonzero mutant check is not meaningful if that gate failed the baseline.
                if (experiment.name().equals("baseline")) {
                    baseline.put(gate, status);
                } else if (status != Status.NOT_RUN && baseline.get(gate) != Status.PASS) {
                    status = Status.BLOCKED;
                }
                IO.println("%-24s %-9s expected=%-4s observed=%s"
                        .formatted(experiment.name(), gate, expected.status(), status));
                outcomes.add(object(entry("experiment", json(experiment.name())), entry("gate", json(gate.name())),
                        entry("expected", json(expected.status().name())), entry("observed", json(status.name())),
                        entry("returncode", String.valueOf(result.exitCode())), entry("log", json(result.log()))));
                if (status != expected.status() && (status != Status.NOT_RUN || requireFormal)) {
                    asExpected = false;
                }
            }
        } finally {
            delete(workspace);
        }
    }
    Files.createDirectories(Path.of("reports"));
    Files.writeString(Path.of("reports/experiments-java.json"), object(
            entry("timestamp", json(Instant.now().toString())),
            entry("outcomes", "[\n" + String.join(",\n", outcomes) + "\n]")) + "\n");
    IO.println("Inspect reports/experiments-java.json, especially formal failure logs.");
    System.exit(asExpected ? 0 : 1);
}

void copyProject(Path workspace) throws IOException {
    Path root = Path.of("");
    try (var paths = Files.walk(root)) {
        for (Path path : (Iterable<Path>) paths::iterator) {
            boolean skipped = StreamSupport.stream(path.spliterator(), false)
                    .anyMatch(part -> NOT_COPIED.contains(part.toString()));
            if (!skipped && !path.toString().isEmpty()) {
                Files.copy(path, workspace.resolve(path), StandardCopyOption.COPY_ATTRIBUTES);
            }
        }
    }
}

void alter(Path path, Edit edit) throws IOException {
    String content = Files.readString(path);
    int first = content.indexOf(edit.original());
    if (first < 0 || content.indexOf(edit.original(), first + 1) >= 0) {
        throw new IllegalStateException("Expected exactly one mutation site: " + path);
    }
    Files.writeString(path, content.replace(edit.original(), edit.replacement()));
}

Result execute(Path workspace, Gate gate) throws Exception {
    if (gate.tool != null && !onPath(gate.tool)) {
        return new Result(Status.NOT_RUN, "Missing " + gate.tool + " on PATH", null);
    }
    var command = new ArrayList<>(gate.command);
    if (command.size() == 1) {
        command.set(0, workspace.resolve(command.getFirst()).toString());
    }
    Path output = Files.createTempFile("devoxx-pdd-", ".log");
    try {
        var builder = new ProcessBuilder(command).directory(workspace.toFile())
                .redirectErrorStream(true).redirectOutput(output.toFile());
        builder.environment().put("PDD_CHECKS", "java");
        Process process = builder.start();
        if (!process.waitFor(180, TimeUnit.SECONDS)) {
            process.descendants().forEach(ProcessHandle::destroyForcibly);
            process.destroyForcibly();
            return new Result(Status.ERROR, "Timed out", null);
        }
        String log = Files.readString(output);
        int code = process.exitValue();
        boolean rejected = code == gate.rejectionCode && gate.rejectionMarkers.stream().anyMatch(log::contains);
        return new Result(code == 0 ? Status.PASS : rejected ? Status.FAIL : Status.ERROR, log, code);
    } finally {
        Files.delete(output);
    }
}

boolean onPath(String tool) {
    return Stream.of(System.getenv("PATH").split(File.pathSeparator))
            .anyMatch(directory -> Files.isExecutable(Path.of(directory, tool)));
}

void delete(Path directory) throws IOException {
    try (var paths = Files.walk(directory)) {
        for (Path path : paths.sorted(Comparator.reverseOrder()).toList()) {
            Files.delete(path);
        }
    }
}

@SafeVarargs
static String object(Map.Entry<String, String>... entries) {
    return Stream.of(entries).map(e -> json(e.getKey()) + ": " + e.getValue())
            .collect(Collectors.joining(",\n  ", "{\n  ", "\n}"));
}

static String json(String text) {
    var out = new StringBuilder("\"");
    for (char c : text.toCharArray()) {
        switch (c) {
            case '"' -> out.append("\\\"");
            case '\\' -> out.append("\\\\");
            case '\n' -> out.append("\\n");
            default -> out.append(c < ' ' ? "\\" + "u%04x".formatted((int) c) : String.valueOf(c));
        }
    }
    return out.append('"').toString();
}
