# JeKa port of AntennaPod/AntennaPod

Upstream: https://github.com/AntennaPod/AntennaPod (commit 69ed9d1822056030546153aca978a64567703164), original tool: Gradle 9.3.1 with the Android Gradle plugin 9.0.1

Status: builds and runs. The free debug APK built by JeKa starts on an Android 16 emulator; Home, Subscriptions,
Statistics and Settings open, and no crash happens after a reboot of the emulator. The gaps are listed below.

This branch builds with JeKa only: the Gradle files (`build.gradle`, `settings.gradle`, `gradle/`, the wrapper, and
the workflows running Gradle) are removed. To build with Gradle, check out the upstream commit above.

## How to build

The [Android plugin](https://github.com/jeka-dev/android-plugin) isn't released, and needs JeKa 0.11.80 (not released
either). Until then:

```shell
# JeKa from master
git clone https://github.com/jeka-dev/jeka && cd jeka && bash bootstrap.sh project: pack
export PATH="$PWD/core/jeka-output/distrib/bin:$PATH"

# The plugin, from its main branch, published locally as dev.jeka:android-plugin:main-SNAPSHOT
git clone https://github.com/jeka-dev/android-plugin && cd android-plugin && jeka -Djeka.version=. base: pack maven: publishLocal

# From this directory: all the modules and the APK (app/jeka-output/de.danoeh.antennapod.app.apk)
jeka -Djeka.version=. -D@android.acceptLicense=true project: pack
```

With the debug build type and the `free` flavor (`@android.flavor` in `jeka.properties`).

## The JeKa build

- **`jeka.properties` at the root**: lists the 36 modules as child bases and holds what the upstream `common.gradle`
  and `playFlavor.gradle` set for all of them: SDK levels, Java 21, View Binding, `BuildConfig`, flavors, `app_name`.
- **`jeka.properties` and `jeka.project.deps` in each module**: generated from its upstream `build.gradle`
  and from `gradle/libs.versions.toml`: namespace, module dependencies, libraries, annotation processors (Glide), test
  dependencies, `BuildConfig` fields.
- **`app/jeka.properties`**: application id, version, build types (suffix, `resValue`, R8 and resource shrinking in
  release), dependencies of the `play` flavor.
- **One-line `jeka.properties` in `net`, `storage`, `ui`, …**: JeKa passes the properties of a parent folder only
  up to the first folder without a `jeka.properties`.

The Wear OS app (`app-wearos`, Kotlin and Compose) isn't ported: it is a separate app, not needed by the phone app.

## What the build relies on

Besides the usual project setup, the build uses these features of JeKa and of its Android plugin:

- `@android.transitiveRClass=true`, as `android.nonTransitiveRClass=false` in `gradle.properties`: the `R` class of
  each library declares the resources of its dependencies.
- `resValues` in libraries: `common.gradle` gives every module an `app_name`.
- View Binding of platform ids (`@android:id/content`) and of `FragmentContainerView`.
- Desugaring of the records of the dependencies by D8.
- The aar of libraries publishing both a jar and an aar, as Glide.
- The `R` classes generated as bytecode, and javac run in the JeKa process.
- Gradle's conflict resolution for the dependencies of the modules: the greatest version wins, as for Guava, declared
  31.0.1-android by six modules while media3 needs 33.3.1-android.

## Gaps

- **Modules are built one after the other**, while Gradle runs some work in parallel.
- **Flavors in libraries**: libraries get the sources and dependencies of their flavors, but not their resources and
  manifest. So the `play` flavor doesn't build: `playback/cast/src/play` has a manifest and a menu.
- **Flavor dependencies on modules**: `@android.flavors.play.dependencies` takes Maven coordinates only, not
  `../net/sync/wear-interface`.
- **Values computed by Gradle**: `ui/preferences` puts `git rev-parse --short HEAD` in `BuildConfig.COMMIT_HASH`;
  the port uses Gradle's fallback, `Unknown commit`. `net/discovery` reads its API keys from Gradle properties; the
  port uses the default keys of `build.gradle`.
- **Not ported**: per-locale resource filtering (`resourceConfigurations`), lint options per module, `-Xlint` and
  `-Werror` of javac, SpotBugs, Checkstyle, the Play publisher plugin, the instrumented tests.
- **Multi-module properties**: a `jeka.properties` is needed in the intermediate folders (`net`, `storage`, `ui`…),
  as JeKa passes properties only up to the first folder without one (documented behavior).

## Benchmark

`:app:assembleFreeDebug` (Gradle, on the upstream commit) against `project: pack` (JeKa) from the root: both build the 35 libraries and the
debug APK of the free flavor; JeKa also packs the AAR of each library. Median of 3 runs after 1 warm-up, dependencies
already downloaded.

| Scenario | Gradle | JeKa |
|---|---|---|
| Clean build | 44.0 s | 58.3 s |
| No change | 4.8 s | 8.6 s |
| One Java file edited in `ui/common` (most modules depend on it) | 5.2 s | 11.4 s |

- **Clean**: Gradle with `clean` before each run, daemon warm. JeKa with the `jeka-output` folders deleted. Both keep
  their caches in the user home: Gradle's transforms, JeKa's dexed dependencies and extracted AARs.
- **Tools**: Gradle 9.3.1 with its daemon; JeKa 0.11.80-SNAPSHOT (master), no daemon. Temurin JDK 21 for both.
- **Machine**: Apple M4 Pro (14 cores, 48 GB), macOS 26.6.
- **First Gradle build**, with downloads and a cold daemon: 3 min 29 s.

## Notes

- JeKa's files were generated by a script from the Gradle files, then completed by hand (`BuildConfig` fields, app
  options, flavor dependencies).
- `-D@android.acceptLicense=true` accepts the Android SDK license, for JeKa to download the SDK platform.
