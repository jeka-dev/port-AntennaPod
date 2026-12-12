# JeKa port of AntennaPod/AntennaPod

Upstream: https://github.com/AntennaPod/AntennaPod (commit 69ed9d1822056030546153aca978a64567703164), original tool: Gradle 9.3.1 with the Android Gradle plugin 9.0.1

Status: builds and runs. The free debug APK, built by JeKa, starts on an Android 16 emulator; Home, Subscriptions,
Statistics and Settings open without errors. Done with workarounds, listed below.

The Gradle build is unchanged and still works: the JeKa build sits next to it.

## How to build

The [Android plugin](https://github.com/jeka-dev/android-plugin) isn't released, and needs JeKa 0.11.80 (not released
either). Until then:

```shell
# JeKa from master, plus jeka-dev/jeka#552
git clone https://github.com/jeka-dev/jeka && cd jeka && bash bootstrap.sh project: pack
export PATH="$PWD/core/jeka-output/distrib/bin:$PATH"

# The plugin, published locally as dev.jeka:android-plugin:main-SNAPSHOT (from its main branch, with jeka-dev/android-plugin#21)
git clone https://github.com/jeka-dev/android-plugin && cd android-plugin && jeka -Djeka.version=. base: pack maven: publishLocal

# From this directory: all the modules and the APK (app/jeka-output/de.danoeh.antennapod.app.apk)
jeka -Djeka.version=. -D@android.acceptLicense=true project: pack
```

With the debug build type and the `free` flavor (`@android.flavor` in `jeka.properties`).

## The JeKa build

- **`jeka.properties` at the root**: lists the 36 modules as child bases and holds what `common.gradle` and
  `playFlavor.gradle` set for all of them: SDK levels, Java 21, View Binding, `BuildConfig`, flavors, `app_name`.
- **`jeka.properties` and `jeka.project.deps` in each module**: generated from its `build.gradle` and from
  `gradle/libs.versions.toml`: namespace, module dependencies, libraries, annotation processors (Glide), test
  dependencies, `BuildConfig` fields.
- **`app/jeka.properties`**: application id, version, build types (suffix, `resValue`, R8 and resource shrinking in
  release), dependencies of the `play` flavor.
- **One-line `jeka.properties` in `net`, `storage`, `ui`, …**: JeKa passes the properties of a parent folder only
  up to the first folder without a `jeka.properties`.

The Wear OS app (`app-wearos`, Kotlin and Compose) isn't ported: it is a separate app, not needed by the phone app.

## Gaps found in JeKa

Fixed while porting, in jeka-dev/android-plugin#21 and jeka-dev/jeka#552:

- **Transitive R classes.** `android.nonTransitiveRClass=false` makes the `R` class of each library declare the
  resources of its dependencies. The plugin did only the AGP 8 default: libraries failed to compile. New
  `@android.transitiveRClass`.
- **`resValue` in libraries.** Only apps got them; `common.gradle` gives every module `app_name`. Now packed in the
  AAR.
- **View Binding bugs.** Platform ids (`@android:id/content`) and `FragmentContainerView` were not bound.
- **D8 bug.** A dependency using records failed to dex ("global synthetic … without a global-synthetics consumer"),
  as the dependencies are dexed one by one.
- **Libraries publishing a jar and an aar** (Glide). JeKa took the jar, without resources: the app crashed at start
  (`ClassNotFoundException: com.bumptech.glide.R$id`). The Android plugin now asks for the aar, as Gradle does.

Still open:

- **The clean build is slow: about 4 times as slow as Gradle (see below).** Each module generates the `R` classes of
  all its AAR dependencies, up to 116, as Java sources compiled by javac: 1.15 million generated lines, against
  61,000 lines of AntennaPod code. The Android Gradle plugin writes them as bytecode (`R.jar`). Generating bytecode
  would remove most of the gap; modules are also built one after the other.
- **Flavors in libraries**: libraries get the sources and dependencies of their flavors, but not their resources and
  manifest. So the `play` flavor doesn't build: `playback/cast/src/play` has a manifest and a menu.
- **Flavor dependencies on modules**: `@android.flavors.play.dependencies` takes Maven coordinates only, not
  `../net/sync/wear-interface`.
- **Values computed by Gradle**: `ui/preferences` puts `git rev-parse --short HEAD` in `BuildConfig.COMMIT_HASH`;
  the port uses Gradle's fallback, `Unknown commit`. `net/discovery` reads its API keys from Gradle properties; the
  port uses the default keys of `build.gradle`.
- **Not ported**: per-locale resource filtering (`resourceConfigurations`), lint options per module, `-Xlint` and
  `-Werror` of javac, SpotBugs, Checkstyle, the Play publisher plugin, the instrumented tests.
- **Multi-module properties**: having to put a `jeka.properties` in intermediate folders (documented behavior) was
  the first surprise of the port.

## Benchmark

`:app:assembleFreeDebug` (Gradle) against `project: pack` (JeKa) from the root: both build the 35 libraries and the
debug APK of the free flavor; JeKa also packs the AAR of each library. Median of 3 runs after 1 warm-up, dependencies
already downloaded.

| Scenario | Gradle | JeKa |
|---|---|---|
| Clean build | 44.0 s | 168.1 s |
| No change | 5.1 s | 9.3 s |
| One Java file edited in `ui/common` (most modules depend on it) | 4.9 s | 13.6 s |

- **Clean**: Gradle with `clean` before each run, daemon warm. JeKa with the `jeka-output` folders deleted. Both keep
  their caches in the user home: Gradle's transforms, JeKa's dexed dependencies and extracted AARs.
- **Tools**: Gradle 9.3.1 with its daemon; JeKa 0.11.80-SNAPSHOT (master + #552), no daemon. Temurin JDK 21 for
  both.
- **Machine**: Apple M4 Pro (14 cores, 48 GB), macOS 26.6.
- **First Gradle build of the fork**, with downloads and a cold daemon: 3 min 29 s.

## Notes

- JeKa's files were generated by a script from the Gradle files, then completed by hand (`BuildConfig` fields, app
  options, flavor dependencies).
- `-D@android.acceptLicense=true` accepts the Android SDK license, for JeKa to download the SDK platform.
