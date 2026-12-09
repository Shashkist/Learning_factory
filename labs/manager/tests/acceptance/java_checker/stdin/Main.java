import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.Scanner;

public class Main {
    public static void main(String[] args) throws IOException {
        switch (args[0]) {
            case "byte" -> System.out.println("byte " + System.in.read());
            case "line" -> {
                BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
                System.out.println("line " + in.readLine());
            }
            default -> System.out.println("scanner " + new Scanner(System.in).hasNextLine());
        }
    }
}
