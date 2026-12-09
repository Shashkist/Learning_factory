import java.util.concurrent.Executors;
import java.util.concurrent.ForkJoinPool;

public class Main {
    public static void main(String[] args) throws Exception {
        switch (args[0]) {
            case "vthread" -> {
                Thread t = Thread.ofVirtual().start(() -> System.out.println("vt hello"));
                t.join();
                System.out.println("main done");
            }
            case "executor" -> {
                try (var ex = Executors.newVirtualThreadPerTaskExecutor()) {
                    for (int i = 1; i <= 3; i++) {
                        int n = i;
                        ex.submit(() -> System.out.println("task " + n));
                    }
                }
                System.out.println("done");
            }
            case "common" -> {
                ForkJoinPool.commonPool().submit(() -> System.out.println("in common pool")).get();
                System.out.println("main");
            }
            default -> System.out.println("plain");
        }
    }
}
