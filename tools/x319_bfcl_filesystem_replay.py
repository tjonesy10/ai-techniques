"""Bounded public BFCL filesystem replay. Never touches the host filesystem as a tool."""
from __future__ import annotations

import argparse
import ast
import copy
import datetime
import hashlib
import inspect
import json
import time
import typing
from pathlib import Path

PINS = {
    "base.json": "edaea7666e0089062c30f3ac511914d5c27414dbe9b8214488191980d873b145",
    "base-answers.json": "d03b360939e3ca7fe537016349f84868971340393c3d43c1dd9527b8e43102f2",
    "gorilla_file_system.py": "f5a9dc073fdaa13a119244342c145d3da035a165718c1941ce68b1a08be671a3",
}
READ = frozenset(("pwd", "ls", "cat", "find", "wc", "sort", "grep", "du", "tail", "diff"))
MUTATE = frozenset(("cd", "mkdir", "touch", "echo", "mv", "cp", "rm", "rmdir"))


class Unsupported(ValueError):
    pass


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def pinned(source, name):
    raw = (source / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Source hash mismatch: {name}")
    return raw


def load_reference(source):
    """Extract only reviewed pure in-memory classes and default state from exact pinned source.

    Skip all imports (including unused subprocess), use a bounded environment;
    no user/model-generated Python is compiled.
    """
    tree = ast.parse(pinned(source, "gorilla_file_system.py"))
    allowed_names = {"File", "Directory", "GorillaFileSystem"}
    nodes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name in allowed_names
             or isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id == "DEFAULT_STATE"]
    assert len(nodes) == 4
    names = {"isinstance", "list", "ValueError", "File", "Directory", "any", "deepcopy", "float",
             "get_size", "int", "len", "range", "recursive_search", "reversed", "sorted", "sum", "zip"}
    safe = {k: v for k, v in vars(__builtins__ if not isinstance(__builtins__, dict) else __import__("builtins")).items()
            if k in names | {"__build_class__", "str", "bool", "object", "dict", "None"}}
    for n in ast.walk(ast.Module(body=nodes, type_ignores=[])):
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)):
            raise ValueError("Unexpected reference construct")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id not in names:
            raise ValueError("Unexpected reference callable")
        if isinstance(n, ast.Attribute) and n.attr.startswith("__"):
            raise ValueError("Unexpected reference attribute")
    ns = {"__builtins__": safe, "__name__": "pinned_bfcl_memory_reference",
          "datetime": datetime, "deepcopy": copy.deepcopy,
          "Dict": typing.Dict, "List": typing.List, "Optional": typing.Optional, "Union": typing.Union,
          "FILE_CONTENT_EXTENSION": "", "FILES_TAIL_USED": (), "POPULATE_FILE_EXTENSION": ""}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<pinned-bfcl-memory-reference>", "exec"), ns)
    return ns["GorillaFileSystem"], ns["Directory"]


def parse_call(raw, reference_type):
    node = ast.parse(raw, mode="eval").body
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
        raise Unsupported("not plain call")
    name = node.func.id
    if name not in READ | MUTATE:
        raise Unsupported("outside FS catalog")
    if any(k.arg is None for k in node.keywords):
        raise Unsupported("expanded keyword")
    try:
        args = [ast.literal_eval(x) for x in node.args]
        kwargs = {x.arg: ast.literal_eval(x.value) for x in node.keywords}
        if len(kwargs) != len(node.keywords):
            raise Unsupported("duplicate keyword")
        if any(type(x) not in (str, int, bool, type(None)) for x in args + list(kwargs.values())):
            raise Unsupported("nonliteral primitive")
        sig = inspect.signature(getattr(reference_type, name))
        bound = sig.bind(None, *args, **kwargs)
        bound.apply_defaults()
        vals = dict(bound.arguments)
        del vals["self"]
        # No unbounded or dangerous host operations; these values only reach mock code.
        if any(isinstance(v, str) and len(v) > 100_000 for v in vals.values()):
            raise Unsupported("oversize literal")
        return name, vals
    except (TypeError, ValueError, SyntaxError) as exc:
        raise Unsupported("unsupported arguments") from exc


class FlatFS:
    def __init__(self, scenario):
        self.rootname, root = next(iter(scenario["root"].items()))
        self.nodes = {(): None}
        self.cwd = ()
        def load(parent, contents):
            for key, node in contents.items():
                path = parent + (key,)
                if node["type"] == "directory":
                    self.nodes[path] = None
                    load(path, node["contents"])
                elif node["type"] == "file":
                    self.nodes[path] = node["content"]
                else:
                    raise Unsupported("unknown node type")
        load((), root["contents"])

    def children(self, path):
        return [p[-1] for p in self.nodes if p[:-1] == path and p != path]

    def snapshot(self):
        rows = []
        def walk(path):
            rows.append([list(path), self.nodes[path]])
            if self.nodes[path] is None:
                for child in self.children(path):
                    walk(path + (child,))
        walk(())
        return [self.rootname, list(self.cwd), rows]

    def operation(self, name, args):
        cwd, nodes = self.cwd, self.nodes
        def key(k): return cwd + (k,)
        def file(k): return nodes.get(key(k))
        def allowed(k): return not any(c in k for c in '|/\\?%*:"<>')
        def err(s): return {"error": s}
        def missing(k): return err(f"{name}: {k}: No such file or directory")
        if name == "pwd":
            return {"current_working_directory": "/" + "/".join((self.rootname,) + cwd)}
        if name == "ls":
            return {"current_directory_content": [x for x in self.children(cwd) if args["a"] or not x.startswith(".")]}
        if name == "cd":
            folder = args["folder"]
            if folder == "..":
                if not cwd:
                    return err("Cuurent directory is already the root. Cannot go back.")
                self.cwd = cwd[:-1]
                return {}
            path = () if folder.startswith("/") else cwd
            if folder not in ("/", "."):
                for part in folder.strip("/").split("/"):
                    if part == ".":
                        continue
                    path += (part,)
                    if path not in nodes or nodes[path] is not None:
                        return err(f"cd: {folder}: No such directory. You cannot use path to change directory.")
            self.cwd = path
            return {"current_working_directory": path[-1] if path else self.rootname}
        if name in ("mkdir", "touch"):
            k = args["dir_name" if name == "mkdir" else "file_name"]
            prefix = f"mkdir: cannot create directory '{k}': " if name == "mkdir" else f"touch: cannot touch '{k}': "
            if not allowed(k): return err(prefix + "Invalid character")
            if key(k) in nodes: return err(prefix + "File exists")
            nodes[key(k)] = None if name == "mkdir" else ""
            return None
        if name == "echo":
            k, content = args["file_name"], args["content"]
            if not k: return {"terminal_output": content}
            if not allowed(k): return err(f"echo: cannot touch '{k}': Invalid character")
            if key(k) in nodes and nodes[key(k)] is None: raise Unsupported("echo to directory")
            nodes[key(k)] = content
            return None
        if name in ("mv", "cp"):
            src, dst = args["source"], args["destination"]
            s, d = key(src), key(dst)
            verb, past = ("move", "moved") if name == "mv" else ("copy", "copied")
            if s not in nodes: return err(f"{name}: cannot {verb} '{src}': No such file or directory")
            if nodes[s] is None: raise Unsupported("directory copy/move alias semantics")
            if "/" in dst:
                return err("mv: no path allowed in destination. Only file name and folder name is supported for this operation." if name == "mv" else "cp: don't allow path in destination. Only file name and folder name is supported for this operation.")
            label = dst
            if d in nodes:
                if nodes[d] is not None: return err(f"{name}: cannot {verb} '{src}' to '{dst}': Not a directory")
                d += (src,)
                label += "/" + src
                if d in nodes: return err(f"{name}: cannot {verb} '{src}' to '{label}': File exists")
            content = nodes[s]
            if name == "mv": del nodes[s]
            nodes[d] = content
            return {"result": f"'{src}' {past} to '{label}'"}
        if name in ("rm", "rmdir"):
            k = args["file_name" if name == "rm" else "dir_name"]
            p = key(k)
            if p not in nodes: return err(f"{name}: cannot remove '{k}': No such file or directory")
            if name == "rmdir":
                if nodes[p] is not None: return err(f"rmdir: cannot remove '{k}': Not a directory")
                if self.children(p): return err(f"rmdir: failed to remove '{k}': Directory not empty")
            for item in list(nodes):
                if item[:len(p)] == p: del nodes[item]
            return {"result": f"'{k}' removed"}
        if name == "find":
            matches = []
            def visit(parent, prefix):
                for child in self.children(parent):
                    p = parent + (child,)
                    label = prefix + "/" + child
                    if args["name"] is None or args["name"] in child: matches.append(label)
                    if nodes[p] is None: visit(p, label)
            visit(cwd, args["path"].rstrip("/"))
            return {"matches": matches}
        if name == "du":
            size = sum(len(v.encode()) for p, v in nodes.items() if p[:len(cwd)] == cwd and v is not None)
            if not args["human_readable"]: return {"disk_usage": f"{size} bytes"}
            for unit in ("B", "KB", "MB", "GB", "TB"):
                if size < 1024: return {"disk_usage": f"{size:.2f} {unit}"}
                size /= 1024
            return {"disk_usage": f"{size:.2f} PB"}
        if name == "diff":
            a, b = args["file_name1"], args["file_name2"]
            x, y = file(a), file(b)
            if x is None or y is None: return missing(f"{a} or {b}")
            return {"diff_lines": "\n".join(f"- {p}\n+ {q}" for p, q in zip(x.splitlines(), y.splitlines()) if p != q)}
        k = args["file_name"]
        content = file(k)
        if name == "cat":
            if not allowed(k): return err(f"cat: '{k}': Invalid character")
            if key(k) in nodes and content is None: return err(f"cat: {k}: Is a directory")
        if name == "wc" and args["mode"] not in ("l", "w", "c"):
            return err(f"wc: invalid mode '{args['mode']}'")
        if content is None: return missing(k)
        if name == "cat": return {"file_content": content}
        if name == "sort": return {"sorted_content": "\n".join(sorted(content.splitlines()))}
        if name == "grep": return {"matching_lines": [line for line in content.splitlines() if args["pattern"] in line]}
        if name == "tail": return {"last_lines": "\n".join(content.splitlines()[-min(args["lines"], len(content.splitlines())):])}
        if name == "wc":
            mode = args["mode"]
            return {"type": {"l": "lines", "w": "words", "c": "characters"}[mode],
                    "count": {"l": len(content.splitlines()), "w": len(content.split()), "c": len(content)}[mode]}
        raise Unsupported(name)


def reference_snapshot(ref, directory):
    rows, cwd = [], None
    def walk(node, path):
        nonlocal cwd
        if node is ref._current_dir:
            cwd = list(path)
        if isinstance(node, directory):
            rows.append([list(path), None])
            for key, item in node.contents.items():
                walk(item, path + (key,))
        else:
            rows.append([list(path), node.content])
    walk(ref.root, ())
    if cwd is None:
        raise Unsupported("detached cwd")
    return [ref.root.name, cwd, rows]


def load_dialogues(source):
    read = lambda name: [json.loads(x) for x in pinned(source, name).splitlines()]
    answers = {a["id"]: a["ground_truth"] for a in read("base-answers.json")}
    return [(x["id"], x["initial_config"]["GorillaFileSystem"], answers[x["id"]])
            for x in read("base.json") if "GorillaFileSystem" in x["involved_classes"]]


def run(source):
    cls, directory = load_reference(source)
    rows, stops, counts = [], [], {"dialogues": 0, "calls": 0, "mutations": 0, "reads": 0, "later_reads": 0,
                                     "retained_correct": 0, "cold_correct": 0, "replayed_correct": 0,
                                     "replay_prefix_steps": 0, "retained_prefix_steps": 0}
    costs = {"retained_read_cpu_s": 0., "cold_read_cpu_s": 0., "full_replay_cpu_s": 0.}
    for ident, initial, turns in load_dialogues(source):
        counts["dialogues"] += 1
        ref, flat = cls(), FlatFS(initial)
        ref._load_scenario(initial)
        assert flat.snapshot() == reference_snapshot(ref, directory)
        prefix = []
        stopped = None
        for turn, calls in enumerate(turns):
            for step, raw in enumerate(calls):
                try:
                    name, args = parse_call(raw, cls)
                    start = time.process_time()
                    actual = flat.operation(name, args)
                    elapsed = time.process_time() - start
                    expected = getattr(ref, name)(**args)
                    assert actual == expected, "mock output mismatch"
                    state = flat.snapshot()
                    assert state == reference_snapshot(ref, directory), "mock state mismatch"
                except (Unsupported, AttributeError, TypeError, SyntaxError) as exc:
                    stopped = [ident, turn, step, type(exc).__name__]
                    break
                counts["calls"] += 1
                counts["mutations" if name in MUTATE else "reads"] += 1
                row = {"id": ident, "turn": turn, "step": step, "op": name, "call": digest([name, args]),
                       "result": digest(actual), "state": digest(state)}
                if turn > 0 and name in READ:
                    counts["later_reads"] += 1
                    counts["retained_correct"] += actual == expected
                    costs["retained_read_cpu_s"] += elapsed
                    start = time.process_time()
                    cold = FlatFS(initial)
                    cold_result = cold.operation(name, args)
                    costs["cold_read_cpu_s"] += time.process_time() - start
                    start = time.process_time()
                    replay = FlatFS(initial)
                    for op, vals in prefix: replay.operation(op, vals)
                    replay_result = replay.operation(name, args)
                    costs["full_replay_cpu_s"] += time.process_time() - start
                    counts["replay_prefix_steps"] += len(prefix)
                    counts["replayed_correct"] += replay_result == expected
                    counts["cold_correct"] += cold_result == expected
                    row.update(cold_correct=cold_result == expected, replay_correct=replay_result == expected,
                               prefix_steps=len(prefix))
                rows.append(row)
                prefix.append((name, args))
            if stopped: break
        if stopped: stops.append(stopped)
    gates = {"all_matched": counts["calls"] == len(rows), "min_calls": counts["calls"] >= 150,
             "min_later_reads": counts["later_reads"] >= 25,
             "retained_and_replay_exact": counts["retained_correct"] == counts["replayed_correct"] == counts["later_reads"],
             "cold_gap": counts["retained_correct"] - counts["cold_correct"] >= 10,
             "prefix_reduction": counts["replay_prefix_steps"] >= 100}
    return rows, {"counts": counts, "gates": gates, "stops": stops, "costs": costs, "source_sha256": PINS}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--audit", action="store_true")
    a = p.parse_args()
    rows, report = run(a.source)
    a.output.mkdir(parents=True, exist_ok=True)
    if a.audit:
        old = [json.loads(x) for x in (a.output / "rows.jsonl").read_text().splitlines()]
        prior = json.loads((a.output / "report.json").read_text())
        assert old == rows
        assert prior["counts"] == report["counts"] and prior["gates"] == report["gates"] and prior["stops"] == report["stops"]
        (a.output / "audit.json").write_text(json.dumps({"verified_rows": len(rows), "verified_later_reads": report["counts"]["later_reads"], "status": "matched rerun; source tree compared to flat interpreter"}, indent=2)+"\n")
    else:
        (a.output / "rows.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
        (a.output / "report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({"counts": report["counts"], "gates": report["gates"], "costs": report["costs"]}))


if __name__ == "__main__":
    main()
