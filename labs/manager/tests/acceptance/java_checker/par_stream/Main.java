import java.util.stream.IntStream;

public class Main {
    public static void main(String[] args) {
        if (args[0].equals("par")) {
            IntStream.range(0, 6).parallel().forEach(i -> System.out.println("i" + i));
        } else {
            System.out.println("next case");
        }
    }
}
