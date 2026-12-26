package be.devoxx.pdd.http;

import java.util.concurrent.CountDownLatch;

public final class Main {
    private Main() {
    }

    public static void main(String[] args) throws Exception {
        int capacity = args.length > 0 ? Integer.parseInt(args[0]) : 2700;
        int port = args.length > 1 ? Integer.parseInt(args[1]) : 8080;
        TicketServer server = new TicketServer(port, capacity);
        Runtime.getRuntime().addShutdownHook(new Thread(server::close));
        System.out.println("Devoxx demo at http://127.0.0.1:" + server.port());
        new CountDownLatch(1).await();
    }
}
