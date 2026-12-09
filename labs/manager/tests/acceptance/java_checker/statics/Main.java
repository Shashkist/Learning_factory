import java.util.ArrayList;
import java.util.List;

public class Main {
    static final List<String> SEEN = new ArrayList<>();
    static int counter = 0;

    static {
        System.out.println("init");
    }

    public static void main(String[] args) {
        SEEN.add(args[0]);
        counter++;
        System.out.println(SEEN + " " + counter);
    }
}
