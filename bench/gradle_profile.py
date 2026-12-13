"""Sums the task durations of a Gradle profile report (--profile) by task name, over all the modules, and lists
the tasks executed (not up to date).

Usage: python3 bench/gradle_profile.py <profile.html>

The tasks of a module run one after the other, but Gradle's workers run part of their work in the background: the
sum of the task durations is not the wall time of the build.
"""
import collections
import re
import sys


def seconds(text):
    total = 0.0
    for value, unit in re.findall(r"([\d.]+)(h|m|s)", text):
        total += float(value) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total


def main():
    html = open(sys.argv[1]).read()
    summary = re.findall(r"<td>(Total Build Time|Startup|Settings and buildSrc|Loading Projects|Configuring Projects|"
                         r"Artifact Transforms|Task Execution)</td>\s*<td class=\"numeric\">([^<]*)</td>", html)
    for label, value in summary:
        print("%-26s %7.1f s" % (label, seconds(value)))
    tasks = collections.Counter()
    counts = collections.Counter()
    results = collections.Counter()
    executed = []
    tasks_section = html[html.index("<h2>Task Execution</h2>"):]
    for path, duration, result in re.findall(r"<td class=\"indentPath\">(:[^<]*)</td>\s*"
                                             r"<td class=\"numeric\">([^<]*)</td>\s*<td>([^<]*)</td>",
                                             tasks_section):
        name = path.rsplit(":", 1)[1]
        tasks[name] += seconds(duration)
        counts[name] += 1
        results[result or "executed"] += 1
        if not result:
            executed.append((seconds(duration), path))
    print("Task results: " + ", ".join("%d %s" % (n, r) for r, n in results.most_common()))
    print("Tasks, summed over the modules:")
    for name, total in tasks.most_common(30):
        print("  %7.1f s  %3d x %s" % (total, counts[name], name))
    print("Executed tasks, the longest first:")
    for duration, path in sorted(executed, reverse=True)[:40]:
        print("  %7.2f s  %s" % (duration, path))

if __name__ == "__main__":
    main()
