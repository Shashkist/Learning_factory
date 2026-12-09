public class Main {
    public static void main(String[] args) {
        if (args[0].equals("go")) {
            for (int i = 0; i < 70; i++) {
                Thread d = new Thread(() -> {
                    while (true) {
                        try {
                            Thread.sleep(100);
                        } catch (InterruptedException e) {
                            return;
                        }
                    }
                });
                d.setDaemon(true);
                d.start();
            }
            Thread late = new Thread(() -> {
                try {
                    Thread.sleep(600);
                } catch (InterruptedException e) {
                    return;
                }
                System.out.println("late go");
            });
            late.start();
            System.out.println("main go");
        } else {
            System.out.println("plain " + args[0]);
        }
    }
}
