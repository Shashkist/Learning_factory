public class Main {
    public static void main(String[] args) throws Exception {
        if (args[0].equals("spin")) {
            Thread t = new Thread(() -> {
                while (true) {
                    Thread.onSpinWait();
                }
            });
            t.start();
            System.out.println("m");
            System.exit(2);
        } else if (args[0].equals("sleeper")) {
            Thread t = new Thread(() -> {
                try {
                    Thread.sleep(300);
                } catch (InterruptedException e) {
                    return;
                }
                System.out.println("never");
            });
            t.start();
            System.out.println("m2");
            Runtime.getRuntime().halt(0);
        } else {
            Thread.sleep(800);
            System.out.println("plain");
        }
    }
}
