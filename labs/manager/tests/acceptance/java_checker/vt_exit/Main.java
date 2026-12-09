public class Main {
    public static void main(String[] args) throws Exception {
        if (args[0].equals("exit")) {
            Thread t = Thread.ofVirtual().start(() -> {
                System.out.println("vt before");
                System.exit(3);
                System.out.println("vt after");
            });
            t.join();
            System.out.println("main after");
        } else {
            System.out.println("plain " + args[0]);
        }
    }
}
