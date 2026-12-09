public class Main {
    public static void main(String[] args) {
        switch (args[0]) {
            case "throwable" -> {
                try {
                    System.out.println("a");
                    System.exit(5);
                } catch (Throwable t) {
                    System.out.println("caught");
                }
                System.out.println("after");
            }
            case "security" -> {
                try {
                    System.out.println("b");
                    System.exit(0);
                } catch (SecurityException e) {
                    System.out.println("se");
                } finally {
                    System.out.println("fin");
                }
            }
            case "halt" -> {
                try {
                    System.out.println("c");
                    Runtime.getRuntime().halt(9);
                } catch (Throwable t) {
                    System.out.println("caught halt");
                } finally {
                    System.out.println("fin halt");
                }
            }
            default -> System.out.println("plain");
        }
    }
}
