public class Main {
    public static void main(String[] args) {
        switch (args[0]) {
            case "late" -> {
                Thread t = new Thread(() -> {
                    try {
                        Thread.sleep(600);
                    } catch (InterruptedException e) {
                        return;
                    }
                    System.out.println("late " + args[1]);
                });
                t.start();
                System.out.println("main " + args[1]);
            }
            case "daemon" -> {
                Thread t = new Thread(() -> {
                    while (true) {
                        try {
                            Thread.sleep(50);
                        } catch (InterruptedException e) {
                            return;
                        }
                    }
                });
                t.setDaemon(true);
                t.start();
                System.out.println("daemon " + args[1]);
            }
            case "hang" -> {
                Thread t = new Thread(() -> {
                    while (true) {
                        try {
                            Thread.sleep(50);
                        } catch (InterruptedException e) {
                            return;
                        }
                    }
                });
                t.start();
                System.out.println("hang");
            }
            default -> System.out.println("plain " + args[1]);
        }
    }
}
