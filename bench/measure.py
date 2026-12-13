"""Runs a command and prints its wall time and the CPU time used by the whole machine meanwhile (Linux only):
the ratio is the number of cores kept busy, whatever the processes (Gradle daemon, workers, aapt2...).

Usage: python3 bench/measure.py <label> <command>
"""
import os
import subprocess
import sys
import time


def busy_seconds():
    with open("/proc/stat") as f:
        fields = [int(x) for x in f.readline().split()[1:]]
    idle = fields[3] + fields[4]  # idle and iowait
    return (sum(fields[:8]) - idle) / os.sysconf("SC_CLK_TCK")


def main():
    label, cmd = sys.argv[1], sys.argv[2]
    cpu_start, start = busy_seconds(), time.time()
    result = subprocess.run(cmd, shell=True)
    wall, cpu = time.time() - start, busy_seconds() - cpu_start
    print("MEASURE %-24s wall %6.1f s  cpu %6.1f s  cores busy %.2f  exit %d"
          % (label, wall, cpu, cpu / wall, result.returncode), flush=True)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
