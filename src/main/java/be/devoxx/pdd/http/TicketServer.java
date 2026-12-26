package be.devoxx.pdd.http;

import be.devoxx.pdd.application.TicketInventory;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A real HTTP boundary, intentionally loopback-only. */
public final class TicketServer implements AutoCloseable {
    private final HttpServer server;
    private final ExecutorService executor;

    public TicketServer(int port, int capacity) throws IOException {
        TicketInventory inventory = new TicketInventory(capacity);
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        executor = Executors.newFixedThreadPool(8);
        server.setExecutor(executor);
        server.createContext("/tickets", exchange -> handle(exchange, inventory));
        server.start();
    }

    private static void handle(HttpExchange exchange, TicketInventory inventory) throws IOException {
        try (exchange) {
            String path = exchange.getRequestURI().getPath();
            String method = exchange.getRequestMethod();
            if ("/tickets".equals(path) && "GET".equals(method)) {
                var state = inventory.snapshot();
                send(exchange, 200, json(state.registered(), state.capacity()));
            } else if ("/tickets/reserve".equals(path) && "POST".equals(method)) {
                var result = inventory.reserve();
                send(exchange, result.accepted() ? 201 : 409,
                        json(result.registered(), result.capacity()));
            } else if ("/tickets".equals(path) || "/tickets/reserve".equals(path)) {
                exchange.getResponseHeaders().set("Allow", "/tickets".equals(path) ? "GET" : "POST");
                send(exchange, 405, "{\"error\":\"method not allowed\"}");
            } else {
                send(exchange, 404, "{\"error\":\"not found\"}");
            }
        }
    }

    private static String json(int registered, int capacity) {
        return "{\"registered\":" + registered + ",\"capacity\":" + capacity + "}";
    }

    private static void send(HttpExchange exchange, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json");
        exchange.sendResponseHeaders(status, bytes.length);
        exchange.getResponseBody().write(bytes);
    }

    public int port() {
        return server.getAddress().getPort();
    }

    @Override
    public void close() {
        server.stop(0);
        executor.shutdownNow();
    }
}
