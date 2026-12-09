import java.util.ArrayList;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        if (args[0].equals("fill")) {
            List<byte[]> keep = new ArrayList<>();
            while (true) {
                keep.add(new byte[1 << 20]);
            }
        }
        System.out.println(args[0]);
    }
}
