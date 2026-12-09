public class Main {
    public static void main(String[] args) {
        try {
            if (args[0].equals("none")) {
                System.out.println("no input");
                System.exit(1);
            }
            System.out.println(Integer.parseInt(args[0]) * 2);
        } catch (Exception e) {
            System.out.println("caught " + e);
        } finally {
            System.out.println("finally");
        }
    }
}
