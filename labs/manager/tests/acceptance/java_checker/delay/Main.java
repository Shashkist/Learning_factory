import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public class Main {
    public static void main(String[] args) throws Exception {
        switch (args[0]) {
            case "ortimeout" -> {
                CompletableFuture<String> f = new CompletableFuture<String>().orTimeout(100, TimeUnit.MILLISECONDS);
                CompletableFuture<String> g = f.whenComplete((v, e) -> System.out.println("orTimeout fired " + e.getClass().getSimpleName()));
                try {
                    g.join();
                } catch (RuntimeException e) {
                    // the timeout is the expected end of the future
                }
                System.out.println("main done");
            }
            case "complete" -> {
                CompletableFuture<Void> f = new CompletableFuture<String>()
                        .completeOnTimeout("dflt", 100, TimeUnit.MILLISECONDS)
                        .thenAccept(v -> System.out.println("completeOnTimeout " + v));
                f.join();
                System.out.println("main done");
            }
            case "delayed" -> {
                CompletableFuture.runAsync(() -> System.out.println("delayed run"),
                        CompletableFuture.delayedExecutor(100, TimeUnit.MILLISECONDS)).join();
                System.out.println("main done");
            }
            default -> System.out.println("plain");
        }
    }
}
