import dev.jeka.core.api.system.JkProperties;
import dev.jeka.core.tool.JkDoc;
import dev.jeka.core.tool.JkPostInit;
import dev.jeka.core.tool.KBean;
import dev.jeka.plugins.android.AndroidKBean;

@JkDoc("""
        Puts the keys of the Podcast Index API in BuildConfig, as the Gradle build of AntennaPod does: those of the
        podcastindexApiKey and podcastindexApiSecret properties (command line, jeka.properties or
        ~/.jeka/global.properties), or the default ones.""")
class PodcastIndexKeys extends KBean {

    private static final String DEFAULT_KEY = "XTMMQGA2YZ4WJUBYY4HK";

    private static final String DEFAULT_SECRET = "XAaAhk4^2YBsTE33vdbwbZNj82ZRLABDDqFdKe7x";

    @JkPostInit
    private void postInit(AndroidKBean androidKBean) {
        JkProperties properties = getRunbase().getProperties();
        androidKBean.buildConfigFields = "String PODCASTINDEX_API_KEY=\""
                + properties.get("podcastindexApiKey", DEFAULT_KEY) + "\"; String PODCASTINDEX_API_SECRET=\""
                + properties.get("podcastindexApiSecret", DEFAULT_SECRET) + "\"";
    }

}
