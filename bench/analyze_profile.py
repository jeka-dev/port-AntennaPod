"""Summarizes async-profiler outputs in collapsed format, recorded with the 'threads' option.

Usage: python3 bench/analyze_profile.py <interval-ms> <file.collapsed>...

Prints, in seconds (samples x interval):
- the time per thread group (main, JIT compilers, GC, workers...);
- for the main thread, the inclusive time of the methods of JeKa and of the tools it runs (javac, D8, aapt2...), the
  biggest first.
"""
import collections
import re
import sys

# Frames of interest on the main thread, as regexes on 'package.Class.method'
GROUPS = [
    ("javac", r"^com\.sun\.tools\.javac\."),
    ("D8 / R8", r"^com\.android\.tools\.r8\."),
    ("manifest merger", r"^com\.android\.manifmerger\."),
    ("zip compression", r"^java\.util\.zip\.Deflater\."),
    ("class loading", r"^java\.lang\.ClassLoader\.(loadClass|defineClass)"),
    ("waiting for aapt2", r"^dev\.jeka\.plugins\.android\.Aapt2Daemons\.run$"),
]


def thread_group(frames):
    """The group of the thread of a stack: by its frames for the JIT compilers, whose extra threads end before the
    profile is written and lose their name, else by its name, truncated to 15 characters by Linux."""
    if any(frame.startswith("CompileBroker::") for frame in frames):
        return "JIT C2" if any(frame.startswith("C2Compiler::") for frame in frames) else "JIT C1"
    name = re.sub(r"\s*tid=\d+", "", frames[0]).strip("[]")
    if name == "DestroyJavaVM":  # the main thread, renamed when main() returns
        return "main"
    for prefix, group in [("GC Thread", "GC"), ("G1 ", "GC"), ("VM Thread", "VM"), ("ForkJoinPool", "fork-join pool")]:
        if name.startswith(prefix):
            return group
    return re.sub(r"[-#]?\d+$", "", name) or "other (ended)"


def main():
    interval = float(sys.argv[1]) / 1000
    threads = collections.Counter()
    methods = collections.Counter()
    groups = collections.Counter()
    main_total = 0
    for path in sys.argv[2:]:
        with open(path) as f:
            for line in f:
                stack, _, count = line.rstrip().rpartition(" ")
                if not count.isdigit():
                    continue
                count = int(count)
                frames = stack.split(";")
                group = thread_group(frames)
                threads[group] += count
                if group != "main":
                    continue
                main_total += count
                names = [frame.replace("/", ".").removesuffix("_[j]").removesuffix("_[i]")
                         for frame in frames[1:]]
                for name in set(names):
                    if name.startswith("dev.jeka."):
                        methods[name] += count
                for label, regex in GROUPS:
                    if any(re.search(regex, name) for name in names):
                        groups[label] += count
    print("Threads (s):")
    for group, count in threads.most_common(15):
        print("  %-28s %7.1f" % (group, count * interval))
    print("Main thread: %.1f s, of which (inclusive):" % (main_total * interval))
    for label, count in groups.most_common():
        print("  %-28s %7.1f" % (label, count * interval))
    print("JeKa methods on the main thread, inclusive (s):")
    for name, count in methods.most_common(45):
        print("  %7.1f  %s" % (count * interval, name))


if __name__ == "__main__":
    main()
