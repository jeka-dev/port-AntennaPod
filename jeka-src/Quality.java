import dev.jeka.core.api.depmanagement.JkDependencySet;
import dev.jeka.core.api.depmanagement.JkRepo;
import dev.jeka.core.api.depmanagement.resolution.JkDependencyResolver;
import dev.jeka.core.api.java.JkJavaProcess;
import dev.jeka.core.api.project.JkProject;
import dev.jeka.core.api.system.JkLog;
import dev.jeka.core.api.system.JkProcResult;
import dev.jeka.core.tool.JkDoc;
import dev.jeka.core.tool.KBean;
import dev.jeka.core.tool.builtins.project.ProjectKBean;

import java.io.File;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

@JkDoc("""
        Checks the code of all the modules as the Gradle build of AntennaPod does (common.gradle): Checkstyle on the
        Java sources, SpotBugs on the compiled classes. Fails on violations.
        Run 'jeka quality: checkstyle spotbugs' from the root.""")
class Quality extends KBean {

    @JkDoc("Version of Checkstyle.")
    public String checkstyleVersion = "10.12.0";

    @JkDoc("Version of SpotBugs.")
    public String spotbugsVersion = "4.8.6";

    @JkDoc("Runs Checkstyle (config/checkstyle/checkstyle.xml) on the Java sources of main, free and play.")
    public void checkstyle() {
        Path configDir = getBaseDir().resolve("config/checkstyle");
        List<String> sourceDirs = new ArrayList<>();
        for (Path module : modules()) {
            for (String sourceSet : List.of("main", "free", "play")) {
                Path dir = module.resolve("src/" + sourceSet + "/java");
                if (Files.isDirectory(dir)) {
                    sourceDirs.add(dir.toString());
                }
            }
        }
        List<String> args = new ArrayList<>(List.of("-c", configDir.resolve("checkstyle.xml").toString()));
        args.addAll(sourceDirs);
        JkProcResult result = JkJavaProcess.ofJava("com.puppycrawl.tools.checkstyle.Main")
                .setClasspath(tool("com.puppycrawl.tools:checkstyle:" + checkstyleVersion))
                .addJavaOptions("-Dconfig_loc=" + configDir)
                .addParams(args)
                .setFailOnError(false).setLogWithJekaDecorator(true)
                .exec();
        if (result.getExitCode() != 0) {
            throw new IllegalStateException("Checkstyle found " + result.getExitCode() + " violation(s): see above.");
        }
        JkLog.info("Checkstyle: no violation in %s source folders.", sourceDirs.size());
    }

    @JkDoc("Runs SpotBugs (effort max, level medium, config/spotbugs/exclude.xml) on the classes of each module.")
    public void spotbugs() {
        List<Path> spotbugs = tool("com.github.spotbugs:spotbugs:" + spotbugsVersion);
        Path reportDir = getOutputDir().resolve("spotbugs");
        createDirectories(reportDir);
        int bugCount = 0;
        for (ProjectKBean projectKBean : getRunbase().loadChildren(ProjectKBean.class)) {
            JkProject project = projectKBean.project;
            project.compilation.runIfNeeded();
            Path classDir = project.compilation.layout.resolveClassDir();
            if (!Files.isDirectory(classDir)) {
                continue;
            }
            String name = getBaseDir().relativize(project.getBaseDir().toAbsolutePath().normalize()).toString();
            Path report = reportDir.resolve(name.replace('/', '-') + ".xml");
            String auxClasspath = project.compilation.resolveDependenciesAsFiles().stream()
                    .map(Path::toString).collect(Collectors.joining(File.pathSeparator));
            JkJavaProcess.ofJava("edu.umd.cs.findbugs.FindBugs2")
                    .setClasspath(spotbugs)
                    .addJavaOptions("-Xmx2g")
                    .addParams("-effort:max", "-medium",
                            "-exclude", getBaseDir().resolve("config/spotbugs/exclude.xml").toString(),
                            "-auxclasspath", auxClasspath,
                            "-xml:withMessages", "-output", report.toString(),
                            classDir.toString())
                    .setLogWithJekaDecorator(true)
                    .exec();
            int moduleBugs = countBugs(report);
            if (moduleBugs > 0) {
                JkLog.warn("SpotBugs: %s bug(s) in %s, see %s", moduleBugs, name, report);
            }
            bugCount += moduleBugs;
        }
        if (bugCount > 0) {
            throw new IllegalStateException("SpotBugs found " + bugCount + " bug(s): see the reports in "
                    + reportDir + ".");
        }
        JkLog.info("SpotBugs: no bug.");
    }

    private static void createDirectories(Path dir) {
        try {
            Files.createDirectories(dir);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private List<Path> modules() {
        return getRunbase().getChildRunbases().stream().map(runbase -> runbase.getBaseDir()).toList();
    }

    private List<Path> tool(String coordinate) {
        return JkDependencyResolver.of(JkRepo.ofMavenCentral())
                .resolve(JkDependencySet.of(coordinate)).getFiles().toList();
    }

    private static int countBugs(Path report) {
        if (!Files.isRegularFile(report)) {
            return 0;
        }
        try (Stream<String> lines = Files.lines(report)) {
            return (int) lines.flatMap(line -> Stream.of(line.split("<BugInstance ")).skip(1)).count();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

}
