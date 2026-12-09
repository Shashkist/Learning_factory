public class Main {
    public static void main(String[] args) throws Exception {
        switch (args[0]) {
            case "join" -> {
                Thread t = new Thread(() -> {
                    System.out.println("t exits");
                    System.exit(7);
                });
                t.start();
                t.join();
                System.out.println("main after");
            }
            case "halt" -> {
                Thread t = new Thread(() -> {
                    System.out.println("h exits");
                    Runtime.getRuntime().halt(3);
                });
                t.start();
                t.join();
                System.out.println("main after halt");
            }
            default -> System.out.println("plain");
        }
    }
}
