# AntennaPod, built with JeKa

This is [AntennaPod](https://github.com/AntennaPod/AntennaPod), the open-source podcast app, built with
[JeKa](https://jeka.dev) and its [Android plugin](https://github.com/jeka-dev/android-plugin) instead of Gradle.

It's a real-world test: 36 modules (an app and 35 Android libraries), product flavors, View Binding, annotation
processors, R8, Lint, Checkstyle, SpotBugs, unit and instrumented tests. The app built by JeKa runs, its instrumented
tests pass. In the [benchmark](#benchmark), on GitHub Actions, JeKa builds it faster than Gradle with its daemon,
and much faster than Gradle without daemon. With the unit tests, JeKa is 2.7 times faster from scratch, but runs them
all again when nothing changed, where Gradle skips them.

This branch has no Gradle file anymore. The Gradle build is the one of the upstream commit
[`69ed9d1`](https://github.com/AntennaPod/AntennaPod/tree/69ed9d1822056030546153aca978a64567703164) (Gradle 9.3.1,
Android Gradle plugin 9.0.1), from which this port starts.

## Getting started

The build runs with JeKa 0.12.5 (`jeka.version` in `jeka.properties`) and its Android plugin 0.12.5-0, which aren't
released yet: build JeKa from its sources, then the plugin, and publish it in your local JeKa repository (once):

```shell
git clone https://github.com/jeka-dev/jeka && cd jeka
git tag -f 0.12.5 && bash bootstrap.sh project: pack
mkdir -p ~/.jeka/cache/distributions/0.12.5 && cp -r core/jeka-output/distrib/. ~/.jeka/cache/distributions/0.12.5
cd .. && git clone https://github.com/jeka-dev/android-plugin && cd android-plugin
git tag 0.12.5-0 && ../jeka/core/jeka-output/distrib/bin/jeka -Djeka.version=. jekasrc: pack maven: publishLocal
cd ..
```

JeKa downloads the Android SDK parts it needs (platform, build tools, adb, emulator) once you accept the
[Android SDK license](https://developer.android.com/studio/terms). Accept it once for all your projects:

```shell
echo "@android.acceptLicense=true" >> ~/.jeka/global.properties
```

Then, in this repository:

```shell
jeka project: pack
```

- **No Android Studio or SDK to install**: JeKa also downloads the JDK.
- The APK is in `app/jeka-output/de.danoeh.antennapod.app.apk`: debug build of the `free` flavor.

## Everyday commands

Run them from the root of the repository, or from the `app` folder for the commands that talk to a device. A device
is a phone connected with USB debugging, or the emulator that JeKa starts for you.

**Build**

```shell
jeka project: pack                            # builds all the modules and the debug APK
jeka project: pack --clean                    # same, from scratch
jeka project: pack -D@android.flavor=play     # the play flavor (Google Play services, Cast) instead of free
jeka project: pack -D@android.buildType=RELEASE   # release build: R8, resource shrinking (see "Release" below)
```

The modules are built one after the other, in the order of their dependencies. Add `--parallel` to build independent
modules at the same time, each one once the modules it depends on are built.

**Run on a device**

```shell
cd app
jeka android: emulator          # starts an emulator (downloads the system image the first time)
jeka android: devices           # lists the connected devices
jeka android: run               # installs the APK and starts the app
jeka android: logcat            # prints the last logs of the app
jeka android: screenshot        # saves a screenshot in jeka-output/android/screenshots
jeka android: stop uninstall    # stops the app, then uninstalls it
jeka android: emulatorStop      # stops the emulator
```

**Test and check**

```shell
jeka project: test                            # unit tests of all the modules (461 tests, on the JVM)
cd app && jeka android: connectedTest         # instrumented tests, on the device
cd app && jeka android: lint                  # Android Lint of a module (here the app)
jeka quality: checkstyle spotbugs             # Checkstyle and SpotBugs on all the modules
```

**Release**

Set your signing key in `app/jeka.properties` (or on the command line, as below), then build the APK or the Android
App Bundle:

```shell
cd app
jeka project: pack android: bundle -D@android.buildType=RELEASE \
    -D@android.release.keystore=release.jks -D@android.release.keyAlias=antennapod \
    -D@android.release.storePassword=... -D@android.release.keyPassword=...
```

**IDE**

```shell
jeka project: pack intellij: sync    # IntelliJ IDEA
jeka project: pack eclipse: sync     # VS Code (Java extension) and Eclipse
```

**Help**

```shell
jeka android: --doc     # all the commands and options of the Android plugin
jeka android: info      # the configuration of a module: SDK levels, variant, application id...
jeka android: variants  # the flavors and build types of the app
```

## How the build is organized

| File | What it holds |
|---|---|
| `jeka.properties` (root) | The list of modules, and what all of them share: SDK levels, Java 21, View Binding, `BuildConfig`, flavors, languages kept, Lint and javac options. |
| `<module>/jeka.properties` | The namespace of the module, and its own options (Lint checks, `BuildConfig` fields...). |
| `<module>/jeka.project.deps` | The dependencies of the module: other modules (`../model`), libraries, annotation processors, test libraries. |
| `app/jeka.properties` | Application id, version, build types, dependencies of the `play` flavor, instrumented test dependencies. |
| `jeka-src/Quality.java` | The `quality` command: Checkstyle and SpotBugs, with the configuration in `config/`. |
| `ui/preferences/jeka-src/CommitHash.java` | Puts the git commit in `BuildConfig.COMMIT_HASH`. |
| `<module>/jeka-src/MockitoAgent.java` | Runs the unit tests of `model`, `playback/service` and `net/download/service` with Mockito as a Java agent. |
| `net/discovery/jeka-src/PodcastIndexKeys.java` | Puts the Podcast Index API keys in `BuildConfig`. Set yours with `-DpodcastindexApiKey=... -DpodcastindexApiSecret=...`, or in `~/.jeka/global.properties`. |

The folders between the root and the modules (`net`, `storage`, `ui`...) have a one-line `jeka.properties`: JeKa
passes the properties of a folder to its subfolders only through folders that have one.

The JeKa files were first generated from the Gradle files by a script, then completed by hand.

## Not ported

- **The Wear OS app** (`app-wearos`): a separate app, written in Kotlin with Compose.
- **Publishing to Google Play** (the Gradle Play Publisher plugin): it needs a Google Play service account, so it
  couldn't be tested. `jeka android: bundle` builds the bundle to upload.
- **Lint reports 3 errors that Gradle's Lint doesn't**, on 2 of the 36 modules; the 34 others are clean, as with
  Gradle. On `app`, 2 `WrongViewCast`: the id `butPlay` is a `PlayButton` in the app and an `ImageButton` in
  `ui/widget`, a module that Lint gets as a library (AAR) instead of a project, without the Gradle project model. On
  `ui/echo`, 1 `ThreadConstraint` (`Bitmap.compress` after UI calls, in `FinalShareScreen`). Lint of the
  dependencies of a module (`checkDependencies`) isn't ported either: run Lint in each module, or
  `jeka android: lint` from the root for all of them.

## Benchmark

Building the debug APK of the `free` flavor, with all its modules: Gradle on the upstream commit, against JeKa on
this branch. Each row gives the command run, from the root of the project.

On GitHub Actions, `ubuntu-latest` (4 CPUs, AMD EPYC 7763, 15 GB), run
[49236384197](https://github.com/jeka-dev/port-AntennaPod/actions/runs/49236384197):

| | Command | From scratch | From scratch, no cache | Nothing changed | One Java file of `ui/common` edited |
|---|---|---|---|---|---|
| Gradle | `./gradlew :app:assembleFreeDebug -q` | 27.2 s | 155.1 s | 5.0 s | 4.6 s |
| JeKa | `jeka project: pack` | 25.7 s | 91.0 s | 2.4 s | 3.8 s |
| Gradle `--no-daemon` | `./gradlew --no-daemon :app:assembleFreeDebug -q` | 68.6 s | 151.8 s | 23.5 s | 24.0 s |
| Gradle, with tests | `./gradlew :app:assembleFreeDebug testFreeDebugUnitTest testDebugUnitTest -x :app-wearos:testFreeDebugUnitTest -q` | 224.9 s | 363.2 s | 5.8 s | 4.7 s |
| JeKa, with tests | `jeka project: test pack` | 87.7 s | 157.8 s | 15.0 s | 15.6 s |
| Gradle `--no-daemon`, with tests | `./gradlew --no-daemon :app:assembleFreeDebug testFreeDebugUnitTest testDebugUnitTest -x :app-wearos:testFreeDebugUnitTest -q` | 264.1 s | 370.6 s | 31.5 s | 31.0 s |

On an Apple M4 Pro (14 cores, 48 GB), macOS 26.6, busy with other work during the runs (load average 2.6 to 20,
median 4.8, the builds measured included): the runs vary more, as JeKa's from scratch without cache, from 78 s to 94 s.

| | Command | From scratch | From scratch, no cache | Nothing changed | One Java file of `ui/common` edited |
|---|---|---|---|---|---|
| Gradle | `./gradlew :app:assembleFreeDebug -q` | 31.3 s | 164.3 s | 5.3 s | 5.2 s |
| JeKa | `jeka project: pack` | 34.5 s | 77.9 s | 3.5 s | 6.2 s |
| Gradle `--no-daemon` | `./gradlew --no-daemon :app:assembleFreeDebug -q` | 87.5 s | 168.1 s | 29.4 s | 31.0 s |
| Gradle, with tests | `./gradlew :app:assembleFreeDebug testFreeDebugUnitTest testDebugUnitTest -x :app-wearos:testFreeDebugUnitTest -q` | 213.1 s | 355.3 s | 6.5 s | 7.3 s |
| JeKa, with tests | `jeka project: test pack` | 123.5 s | 197.9 s | 15.8 s | 16.5 s |
| Gradle `--no-daemon`, with tests | `./gradlew --no-daemon :app:assembleFreeDebug testFreeDebugUnitTest testDebugUnitTest -x :app-wearos:testFreeDebugUnitTest -q` | 267.3 s | 356.7 s | 35.9 s | 40.7 s |

The rows with tests run the unit tests of the 17 modules that have some (`src/test`), with Robolectric for the
Android code. Gradle needs two task names: the modules with flavors have `testFreeDebugUnitTest`, the others
`testDebugUnitTest`; `app-wearos`, which isn't part of the app, is left out. Gradle runs 433 tests.
When nothing changed, or after an edit that leaves the classes of the tests' classpath the same, both find the tests
up to date and skip them. JeKa still compiles the test sources again and links the test resources with `aapt2` in each
of these modules: the Android plugin adds an action after the test compilation, which turns off its up-to-date check.

Before each measured build:

- **From scratch:** `./gradlew clean -q` for Gradle; every `jeka-output` folder deleted for JeKa. The caches in the
  user home are kept (Gradle's transforms, JeKa's dexed libraries and `R` classes), as are the dependencies,
  downloaded once.
- **From scratch, no cache:** as from scratch, and what the previous builds left in the user home and in the project
  deleted too, as on a new machine where the dependencies are already downloaded. For Gradle: the daemon stopped, the
  transformed AARs and jars (`caches/*/transforms`), the build cache, the compiled build scripts, the compiler and
  file-hash caches, and the `.gradle` folders of the project. For JeKa: the extracted AARs, the dexed libraries and the
  `R` classes (`cache/android`), and the `.jeka-work` folders. The dependencies, the Android SDK and the JDKs are kept.
- **Nothing changed:** nothing, right after the previous build.
- **One Java file edited:** a comment line added at the end of
  `ui/common/src/main/java/de/danoeh/antennapod/ui/common/ToolbarActivity.java`, a class used by most modules.

How it was measured: [`bench/benchmark.py`](bench/benchmark.py), median of 3 runs after a warm-up, JDK 21 for both,
JeKa master (`b08bc40`: 0.11.80, with the tests skipped when up to date) and the Android plugin `main` (`b1d4e1b`). JeKa
also packs an AAR for each library, which Gradle doesn't do to build the app.

- **Gradle** runs with its daemon, warmed up by the previous runs: what a developer gets after the first build of the
  day. It builds the modules one after the other, as the upstream project configures it, without
  `org.gradle.parallel` (the Android Gradle plugin still spreads part of its work over worker threads).
- **JeKa** has no daemon: each build starts a new JVM. It builds the modules one after the other too (without
  `--parallel`). With nothing changed, it reads the classpaths of the modules from its cache instead of resolving
  their dependencies again.
- **Gradle `--no-daemon`** starts a new JVM for each build, as JeKa does, and as CI builds often do: it configures
  the 36 modules again and runs without the JIT warm-up of the daemon.

Both run `aapt2` as daemons, rather than a process per resource compilation or link. The Gradle daemon is stopped
before the next tool is measured.

Where JeKa's time goes ([`jeka-profile.yml`](.github/workflows/jeka-profile.yml), async-profiler): each build starts a
cold JVM, which spends most of its CPU compiling its own code (JIT), about 60 % from scratch, and runs javac and D8
slower than Gradle's warm daemon. After an edit of a comment, both tools compile `ui/common` again and nothing else:
its classes, and so its AAR, are the same.

The GitHub Actions workflow [`jeka-benchmark.yml`](.github/workflows/jeka-benchmark.yml) runs the same benchmark: run
it from the Actions tab, with the ref of the Android plugin to build. Given a second ref (`compare-ref`), it measures
both versions of the plugin on the same runner, one run of each at a time: runners differ more from one another than
most changes of the plugin do.

## The JeKa features this port needed

Porting AntennaPod found gaps in JeKa and its Android plugin, now fixed. In case you port another app, here is what
this one relies on:

- the parallel build of the modules (`--parallel`), each one once the modules it depends on are built, with one
  download of each Android SDK package when several modules need it at the same time;
- the classpaths of the modules read from JeKa's cache when their dependencies haven't changed;
- `aapt2` run as daemons, one per module built at the same time, instead of 105 processes;
- debug builds that skip the second resource link of each library (`@android.verifyResources`: the link of the app
  catches unresolved references) and compress their archives with the fastest level;
- the `R` classes of each AAR dependency generated once for all the modules, and the resolution cache kept in builds
  from scratch;
- the `R.txt` of libraries read from their resource files in debug builds, without `aapt2 link`, the AAR of a library
  created only when its content changes, and the dex of the app's `R` classes cached;
- the `R` class of each library declares the resources of its dependencies (`@android.transitiveRClass=true`, as
  `android.nonTransitiveRClass=false` in Gradle);
- flavors in libraries, with modules as flavor dependencies;
- generated resources (`resValues`) in libraries;
- View Binding of platform ids, of `FragmentContainerView`, and of root views whose id an `<include>` replaces;
- the AAR of libraries publishing both a jar and an AAR (Glide);
- Gradle's resolution of version conflicts between modules (Guava), and of AAR versions managed by a BOM (media3);
- Lint analyzing the Java sources, with the namespace of the app, AppCompat detected, and View Binding layouts seen
  as used;
- the languages kept in the APK (`@android.resourceConfigurations`), Lint options (`lint.disable`, `lint.config`),
  animations off during instrumented tests (`androidTest.animationsDisabled`).
