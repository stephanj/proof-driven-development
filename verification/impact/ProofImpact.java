import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;

import static java.nio.charset.StandardCharsets.UTF_8;

/** Independent reader and reverse traversal of the graph export. */
public final class ProofImpact {
    private final Map<String, List<String>> nodes = new TreeMap<>();
    private final Map<String, List<String>> requirements = new TreeMap<>();
    private final Map<String, List<String>> contracts = new TreeMap<>();
    private final Map<String, Set<String>> callers = new HashMap<>();
    private final Map<String, Set<String>> roots = new HashMap<>();
    private final String revision;
    private final List<String> tools;

    static void require(boolean valid, String reason) {
        if (!valid) throw new IllegalArgumentException(reason);
    }

    ProofImpact(String file) throws IOException, NoSuchAlgorithmException {
        String data = Files.readString(Path.of(file), UTF_8);
        int end = data.lastIndexOf("sha256\t");
        require(end > 0, "missing checksum");
        String payload = data.substring(0, end);
        byte[] checksum = MessageDigest.getInstance("SHA-256").digest(payload.getBytes(UTF_8));
        require(data.substring(end).equals("sha256\t" + HexFormat.of().formatHex(checksum) + "\n"),
                "invalid checksum");
        String[] lines = payload.split("\n");
        String[] header = lines[0].split("\t", -1);
        require(header.length == 5 && header[0].equals("PDD1")
                && !Arrays.asList(header).contains(""), "invalid header");
        tools = List.of(header[1], header[2]);
        revision = header[3] + " (" + header[4] + ")";
        for (int i = 1; i < lines.length; i++) {
            List<String> row = Arrays.asList(lines[i].split("\t", -1));
            require(row.size() >= 3 && !row.contains(""), "invalid record");
            String key = row.get(1);
            var fields = row.subList(2, row.size());
            var target = switch (row.getFirst()) {
                case "node" -> {
                    require(fields.size() >= 2, "invalid node");
                    for (String dep : fields.subList(2, fields.size()))
                        callers.computeIfAbsent(dep, k -> new TreeSet<>()).add(key);
                    yield nodes;
                }
                case "requirement" -> {
                    for (String root : fields.subList(1, fields.size()))
                        roots.computeIfAbsent(root, k -> new TreeSet<>()).add(key);
                    yield requirements;
                }
                case "contract" -> {
                    require(fields.size() == 1, "invalid contract");
                    yield contracts;
                }
                default -> throw new IllegalArgumentException("unknown record");
            };
            require(target.put(key, fields) == null, "duplicate key");
        }
        require(!roots.isEmpty() && nodes.keySet().containsAll(callers.keySet())
                && requirements.keySet().containsAll(contracts.keySet())
                && roots.keySet().stream().allMatch(n -> role(n).equals("theorem")), "incomplete graph");
    }

    private String role(String name) {
        return nodes.getOrDefault(name, List.of("library")).getFirst();
    }

    private void paths(String start, String side, List<String> report) {
        if (!nodes.containsKey(start)) return;
        var queue = new ArrayDeque<String>();
        var paths = new HashMap<String, String>();
        paths.put(start, start);
        queue.add(start);
        while (!queue.isEmpty()) {
            String name = queue.remove();
            if (role(name).equals("theorem")) {
                String ids = String.join(",", roots.getOrDefault(name, Set.of("-")));
                report.add("  " + side + " " + ids + " " + paths.get(name));
            }
            for (String caller : callers.getOrDefault(name, Set.of())) {
                if (!paths.containsKey(caller)) {
                    paths.put(caller, paths.get(name) + " -> " + caller);
                    queue.add(caller);
                }
            }
        }
    }

    private static Set<String> changed(Map<String, ?> before, Map<String, ?> after) {
        var keys = new TreeSet<>(before.keySet());
        keys.addAll(after.keySet());
        keys.removeIf(k -> Objects.equals(before.get(k), after.get(k)));
        return keys;
    }

    private void compare(ProofImpact head, List<String> requested) {
        require(tools.equals(head.tools), "toolchain mismatch");
        var report = new ArrayList<>(List.of("BASE " + revision, "HEAD " + head.revision));
        for (String id : changed(requirements, head.requirements)) report.add("REQUIREMENT " + id);
        for (String id : changed(contracts, head.contracts)) report.add("CONTRACT " + id);
        var changes = changed(nodes, head.nodes);
        var names = new TreeSet<>(changes);
        names.addAll(requested);
        for (String name : names) {
            require(nodes.containsKey(name) || head.nodes.containsKey(name), "unknown declaration");
            if (!requested.contains(name) && role(name).equals("library")
                    && head.role(name).equals("library")) continue;
            String action = !nodes.containsKey(name) ? "ADDED" : !head.nodes.containsKey(name)
                    ? "REMOVED" : changes.contains(name) ? "CHANGED" : "WHAT_IF";
            report.add(action + " " + name);
            paths(name, "base", report);
            head.paths(name, "head", report);
        }
        report.add("REVIEW IMPACT ONLY - run all verification gates");
        report.forEach(System.out::println);
    }

    public static void main(String[] args) {
        try {
            require(args.length >= 2, "usage: ProofImpact BASE.tsv HEAD.tsv [DECLARATION ...]");
            new ProofImpact(args[0]).compare(new ProofImpact(args[1]), Arrays.asList(args).subList(2, args.length));
        } catch (IOException | NoSuchAlgorithmException | IllegalArgumentException e) {
            System.out.println("FULL REVIEW REQUIRED");
            System.err.println(e.getMessage());
            System.exit(2);
        }
    }
}
