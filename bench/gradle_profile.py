"""Sums the task durations of a Gradle profile report (--profile) by task name, over all the modules.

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
    tasks_section = html[html.index("<h2>Task Execution</h2>"):]
    for path, duration in re.findall(r"<td class=\"indentPath\">(:[^<]*)</td>\s*<td class=\"numeric\">([^<]*)</td>",
                                     tasks_section):
        name = path.rsplit(":", 1)[1]
        tasks[name] += seconds(duration)
        counts[name] += 1
    print("Tasks, summed over the modules:")
    for name, total in tasks.most_common(30):
        print("  %7.1f s  %3d x %s" % (total, counts[name], name))


if __name__ == "__main__":
    main()
