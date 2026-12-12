import dev.jeka.core.api.system.JkLog;
import dev.jeka.core.api.system.JkProcResult;
import dev.jeka.core.api.tooling.git.JkGit;
import dev.jeka.core.tool.JkDoc;
import dev.jeka.core.tool.JkPostInit;
import dev.jeka.core.tool.KBean;
import dev.jeka.plugins.android.AndroidKBean;

@JkDoc("Puts the short hash of the git commit in BuildConfig.COMMIT_HASH, as the Gradle build of AntennaPod does.")
class CommitHash extends KBean {

    @JkPostInit
    private void postInit(AndroidKBean androidKBean) {
        androidKBean.buildConfigFields = "String COMMIT_HASH=\"" + commitHash() + "\"";
    }

    // 'Unknown commit' out of a git repository, as the Gradle build
    private String commitHash() {
        try {
            JkProcResult result = JkGit.of(getBaseDir()).addParams("rev-parse", "--short", "HEAD")
                    .setLogWithJekaDecorator(false).setCollectStdout(true).setCollectStderr(true)
                    .setFailOnError(false).exec();
            String commit = result.hasSucceed() ? result.getStdoutAsString().trim() : "";
            return commit.isEmpty() ? "Unknown commit" : commit;
        } catch (RuntimeException e) {
            JkLog.verbose("No git commit: %s", e.getMessage());
            return "Unknown commit";
        }
    }

}
