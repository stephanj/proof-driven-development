"""Review changed proof dependencies. This never selects or skips verification gates."""
from collections import defaultdict, deque
import hashlib
from pathlib import Path
import sys


class Graph:
    def __init__(self, path):
        data = Path(path).read_bytes()
        payload, marker, checksum = data.rpartition(b"sha256\t")
        if not marker or checksum != hashlib.sha256(payload).hexdigest().encode() + b"\n":
            raise ValueError("invalid checksum")
        header, *records = payload.decode().rstrip("\n").split("\n")
        version, pin, lean, commit, state = header.split("\t")
        if version != "PDD1" or not all((pin, lean, commit, state)):
            raise ValueError("invalid header")
        self.tools = pin, lean
        self.revision = f"{commit} ({state})"
        self.nodes, self.requirements, self.contracts = {}, {}, {}
        self.reverse, self.roots = defaultdict(set), defaultdict(set)
        for record in records:
            kind, key, *fields = record.split("\t")
            table = {"node": self.nodes, "requirement": self.requirements,
                     "contract": self.contracts}[kind]
            if key in table or not key or not fields or not all(fields):
                raise ValueError("invalid record")
            table[key] = fields
            if kind == "node":
                role, fingerprint, *deps = fields
                for dep in deps:
                    self.reverse[dep].add(key)
            elif kind == "requirement":
                for root in fields[1:]:
                    self.roots[root].add(key)
            elif len(fields) != 1:
                raise ValueError("invalid contract")
        if (not self.roots or self.reverse.keys() - self.nodes.keys()
                or self.contracts.keys() - self.requirements.keys()
                or any(self.nodes[n][0] != "theorem" for n in self.roots)):
            raise ValueError("incomplete graph")

    def paths(self, start, side):
        if start not in self.nodes:
            return
        queue, seen = deque([(start,)]), {start}
        while queue:
            path = queue.popleft()
            node = path[-1]
            if self.nodes[node][0] == "theorem":
                ids = ",".join(sorted(self.roots.get(node, ()))) or "-"
                yield f"{side} {ids} " + " -> ".join(path)
            for caller in sorted(self.reverse.get(node, ())):
                if caller not in seen:
                    seen.add(caller)
                    queue.append((*path, caller))


def changes(before, after):
    return {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}


def compare(base, head, requested):
    if base.tools != head.tools:
        raise ValueError("toolchain mismatch")
    if set(requested) - base.nodes.keys() - head.nodes.keys():
        raise ValueError("unknown declaration")
    lines = [f"BASE {base.revision}", f"HEAD {head.revision}"]
    for label, old, new in (("REQUIREMENT", base.requirements, head.requirements),
                            ("CONTRACT", base.contracts, head.contracts)):
        lines.extend(f"{label} {key}" for key in sorted(changes(old, new)))
    changed = changes(base.nodes, head.nodes)
    for name in sorted(changed | set(requested)):
        # Library reachability can change without changes to the pinned library.
        if name not in requested and all(g.nodes.get(name, ["library"])[0] == "library"
                                         for g in (base, head)):
            continue
        action = ("ADDED" if name not in base.nodes else "REMOVED" if name not in head.nodes
                  else "CHANGED" if name in changed else "WHAT_IF")
        lines.append(f"{action} {name}")
        lines.extend(base.paths(name, "  base"))
        lines.extend(head.paths(name, "  head"))
    return "\n".join(lines + ["REVIEW IMPACT ONLY - run all verification gates"])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: impact.py BASE.tsv HEAD.tsv [DECLARATION ...]")
    try:
        print(compare(Graph(sys.argv[1]), Graph(sys.argv[2]), sys.argv[3:]))
    except (OSError, ValueError, KeyError) as error:
        print("FULL REVIEW REQUIRED")
        print(error, file=sys.stderr)
        sys.exit(2)
