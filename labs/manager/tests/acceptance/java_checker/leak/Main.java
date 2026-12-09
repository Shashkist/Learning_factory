public class Main {
    public static void main(String[] args) throws InterruptedException {
        if (args[0].equals("spin")) {
            while (true) {
                System.out.println("LEAK");
                Thread.sleep(1);
            }
        }
        Thread.sleep(300);
        System.out.println("ok " + args[0]);
    }
}
