package trial;

import java.io.BufferedReader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.atomic.AtomicInteger;

/** The shared measurement boundary. No buffering policy or formatter lives here. */
public final class Feed implements AutoCloseable {
    private static final AtomicInteger nextId = new AtomicInteger();
    private static final java.io.PrintStream events = System.err;
    private static BufferedReader source;
    private final int id = nextId.incrementAndGet();
    private String text;

    private Feed(String line, char kind) {
        text = line;
        events.println("@lease " + kind + " " + id + " " + line.split("\t", 2)[0]);
    }

    public static synchronized Feed next() throws IOException {
        if (source == null)
            source = Files.newBufferedReader(Path.of(System.getenv("SCC_INPUT")));
        String s = source.readLine();
        if (s != null) return new Feed(s, 'I');
        events.println("@lease EOF");
        return null;
    }

    public static Feed replay(String line) {
        return new Feed(line, 'R');
    }

    public synchronized String line() {
        if (text == null) throw new IllegalStateException("Closed record");
        return text;
    }

    @Override public synchronized void close() {
        if (text == null) throw new IllegalStateException("Already closed");
        text = null;
        events.println("@lease C " + id);
    }
}
