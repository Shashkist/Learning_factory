public class Main {
    public static void main(String[] args) throws Exception {
        if (args[0].equals("spin")) {
            Thread t = new Thread(() -> {
                while (true) {
                    try {
                        System.exit(1);
                    } catch (Throwable t2) {
                    }
                }
            });
            t.start();
            Thread.sleep(2000);
        } else {
            System.out.println("plain " + args[0]);
        }
    }
}
