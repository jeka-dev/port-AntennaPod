import dev.jeka.core.api.java.JkJavaProcess;
import dev.jeka.core.api.project.JkProject;
import dev.jeka.core.tool.JkDoc;
import dev.jeka.core.tool.JkPostInit;
import dev.jeka.core.tool.KBean;
import dev.jeka.core.tool.builtins.project.ProjectKBean;


@JkDoc("Runs the tests with Mockito as a Java agent, for its inline mock maker, as mockitoAgent.gradle of the " +
        "Gradle build of AntennaPod.")
class MockitoAgent extends KBean {

    @JkPostInit
    private void postInit(ProjectKBean projectKBean) {
        JkProject project = projectKBean.project;
        // Just before the tests: the mockito-core jar of the test classpath
        project.test.processor.preActions.append("mockito-agent", () -> {
            JkJavaProcess process = project.test.processor.getForkingProcess();
            if (process == null) {
                return;
            }
            project.test.getTestClasspath().toList().stream()
                    .filter(path -> path.getFileName().toString().startsWith("mockito-core-"))
                    .findFirst()
                    .ifPresent(jar -> process.addJavaOptions("-javaagent:" + jar));
        });
    }

}
