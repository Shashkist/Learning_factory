public class Main {
    public static void main(String[] args) {
        if (args[0].equals("spin")) {
            while (true) {
                System.out.println("this line is printed again and again without end");
            }
        }
        System.out.println(args[0]);
    }
}
