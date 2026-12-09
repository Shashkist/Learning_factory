public class Main {
    public static void main(String[] args) {
        switch (args[0]) {
            case "add" -> System.out.println(Integer.parseInt(args[1]) + Integer.parseInt(args[2]));
            case "hello" -> Helper.twoLines();
            case "pid" -> System.out.println(ProcessHandle.current().pid());
            default -> System.out.println("?");
        }
    }
}
