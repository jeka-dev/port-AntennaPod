"""Times the build of the debug APK of AntennaPod (free flavor, all its modules) with Gradle, on the upstream
checkout, and with JeKa, on this branch, in four scenarios: from scratch, from scratch without the caches of the
previous builds, nothing changed, one Java file edited.
Prints the median of the runs after a warm-up, and writes a Markdown table.

Usage: python3 bench/benchmark.py --upstream <dir> --port <dir> --gradle <command> --jeka <command>
           [--runs 3] [--tools gradle,jeka,gradle-no-daemon,gradle-test,jeka-test,gradle-no-daemon-test]
           [--scenarios clean,no-cache,no-change,one-edit] [--markdown <file>]
           [--gradle-user-home <dir>] [--jeka-user-home <dir>]

--gradle and --jeka are the commands running the tools from their directory, as './gradlew' and 'jeka'.
"""
import argparse
import glob
import os
import shutil
import statistics
import subprocess
import sys
import time

# Used by most modules: editing it compiles again the modules depending on ui/common
EDITED = "ui/common/src/main/java/de/danoeh/antennapod/ui/common/ToolbarActivity.java"

SCENARIOS = {
    "clean": "From scratch",
    "no-cache": "From scratch, no cache",
    "no-change": "Nothing changed",
    "one-edit": "One Java file of `ui/common` edited",
}


def run(cmd, cwd):
    start = time.time()
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    elapsed = time.time() - start
    if result.returncode != 0:
        print("FAILED (exit %d): %s\n%s" % (result.returncode, cmd, (result.stdout + result.stderr)[-3000:]))
        sys.exit(1)
    return elapsed


def rmtree(path):
    # A process just stopped may still be writing to it
    for attempt in range(10):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            if attempt == 9:
                raise
            time.sleep(1)


def tools(args):
    gradle_build = ":app:assembleFreeDebug -q"
    # The unit tests of the modules: flavored ones have testFreeDebugUnitTest, the others testDebugUnitTest.
    # app-wearos, not part of the app, is left out.
    gradle_tests = (":app:assembleFreeDebug testFreeDebugUnitTest testDebugUnitTest "
                    "-x :app-wearos:testFreeDebugUnitTest -q")

    def gradle_clean():
        run(args.gradle + " clean -q", args.upstream)

    def jeka_clean():
        for out in glob.glob(os.path.join(args.port, "**", "jeka-output"), recursive=True):
            shutil.rmtree(out)

    # From scratch, without what the previous builds left in the user home and in the project: the downloads
    # (dependencies, Android SDK, JDKs, tools) are kept.
    def gradle_no_cache():
        # The daemon keeps in memory the state of the caches deleted: a new one is started
        run(args.gradle + " --stop -q", args.upstream)
        gradle_clean()
        run(args.gradle + " --stop -q", args.upstream)
        caches = os.path.join(args.gradle_user_home, "caches")
        # Transformed AARs and jars (extracted, dexed...), build cache, compiled build scripts, compiler analysis
        for pattern in ("*/transforms", "transforms-*", "build-cache-*", "jars-*", "*/groovy-dsl", "*/kotlin-dsl",
                        "*/javaCompile", "*/fileHashes", "*/fileContent"):
            for path in glob.glob(os.path.join(caches, pattern)):
                rmtree(path)
        for path in glob.glob(os.path.join(args.upstream, "**", ".gradle"), recursive=True):
            rmtree(path)

    def jeka_no_cache():
        jeka_clean()
        cache = os.path.join(args.jeka_user_home, "cache", "android")
        # Extracted AARs, dexed libraries, R classes
        for name in ("aars", "dex", "r-classes"):
            rmtree(os.path.join(cache, name))
        # Compiled jeka-src, cached classpaths
        for path in glob.glob(os.path.join(args.port, "**", ".jeka-work"), recursive=True):
            rmtree(path)

    # key: (label, directory, command run, command shown in the table, preparations of a build from scratch,
    # with and without the caches)
    return {
        "gradle": ("Gradle", args.upstream, args.gradle + " " + gradle_build,
                   "./gradlew " + gradle_build, gradle_clean, gradle_no_cache),
        "jeka": ("JeKa", args.port, args.jeka + " project: pack", "jeka project: pack", jeka_clean, jeka_no_cache),
        "gradle-no-daemon": ("Gradle `--no-daemon`", args.upstream, args.gradle + " --no-daemon " + gradle_build,
                             "./gradlew --no-daemon " + gradle_build, gradle_clean, gradle_no_cache),
        # The same builds, running the unit tests of the modules too
        "gradle-test": ("Gradle, with tests", args.upstream, args.gradle + " " + gradle_tests,
                        "./gradlew " + gradle_tests, gradle_clean, gradle_no_cache),
        "jeka-test": ("JeKa, with tests", args.port, args.jeka + " project: test pack", "jeka project: test pack",
                      jeka_clean, jeka_no_cache),
        "gradle-no-daemon-test": ("Gradle `--no-daemon`, with tests", args.upstream,
                                  args.gradle + " --no-daemon " + gradle_tests,
                                  "./gradlew --no-daemon " + gradle_tests, gradle_clean, gradle_no_cache),
        # Not in the default comparison: they build independent modules at the same time
        "gradle-parallel": ("Gradle `--parallel`", args.upstream, args.gradle + " --parallel " + gradle_build,
                            "./gradlew --parallel " + gradle_build, gradle_clean, gradle_no_cache),
        "jeka-parallel": ("JeKa `--parallel`", args.port, args.jeka + " project: pack --parallel",
                          "jeka project: pack --parallel", jeka_clean, jeka_no_cache),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True)
    parser.add_argument("--port", required=True)
    parser.add_argument("--gradle", required=True)
    parser.add_argument("--jeka", required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--tools", default="gradle,jeka,gradle-no-daemon,gradle-test,jeka-test,gradle-no-daemon-test")
    parser.add_argument("--scenarios", default="clean,no-cache,no-change,one-edit")
    parser.add_argument("--gradle-user-home",
                        default=os.environ.get("GRADLE_USER_HOME", os.path.expanduser("~/.gradle")))
    parser.add_argument("--jeka-user-home",
                        default=os.environ.get("JEKA_USER_HOME", os.path.expanduser("~/.jeka")))
    parser.add_argument("--markdown")
    args = parser.parse_args()
    all_tools = tools(args)
    tool_keys = args.tools.split(",")
    scenario_keys = args.scenarios.split(",")
    medians = {}
    for key in tool_keys:
        label, root, cmd, shown, clean, no_cache = all_tools[key]
        edited = os.path.join(root, EDITED)
        with open(edited) as f:
            original = f.read()
        edits = [0]

        def edit():
            edits[0] += 1
            with open(edited, "w") as f:
                f.write(original + "// edit %d\n" % edits[0])

        prepares = {"clean": clean, "no-cache": no_cache, "no-change": lambda: None, "one-edit": edit}
        try:
            for scenario in scenario_keys:
                prepare = prepares[scenario]
                prepare()
                run(cmd, root)  # warm-up
                times = []
                for _ in range(args.runs):
                    prepare()
                    times.append(run(cmd, root))
                medians[(key, scenario)] = statistics.median(times)
                print("%-10s %-18s %s  median %.1f s" % (scenario, key, ["%.1f" % t for t in times],
                                                          medians[(key, scenario)]), flush=True)
        finally:
            with open(edited, "w") as f:
                f.write(original)
        # The Gradle daemon would keep its memory while the next tool is measured
        run(args.gradle + " --stop -q", args.upstream)

    # A row per tool, with its command line
    lines = ["| | Command | " + " | ".join(SCENARIOS[scenario] for scenario in scenario_keys) + " |",
             "|---|---|" + "---|" * len(scenario_keys)]
    for key in tool_keys:
        label, _, _, shown, _, _ = all_tools[key]
        lines.append("| " + label + " | `" + shown + "` | "
                     + " | ".join("%.1f s" % medians[(key, scenario)] for scenario in scenario_keys) + " |")
    table = "\n".join(lines)
    print(table)
    if args.markdown:
        with open(args.markdown, "a") as f:
            f.write(table + "\n")


if __name__ == "__main__":
    main()
