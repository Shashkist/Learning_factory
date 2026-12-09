public class Main {
    public static void main(String[] args) {
        if (args[0].equals("boom")) {
            System.out.println("before");
            throw new IllegalStateException("boom");
        }
        System.out.println(args[0]);
    }
}
