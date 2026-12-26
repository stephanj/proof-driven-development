package be.devoxx.pdd;

import be.devoxx.pdd.application.TicketInventory;
import be.devoxx.pdd.domain.TicketPolicy;
import be.devoxx.pdd.http.TicketServer;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

/** Dependency-free smoke/behavior suite, also reused by JUnit. */
public final class Checks {
    private Checks() {
    }

    public static void equal(Object expected, Object actual) {
        if (!expected.equals(actual)) {
            throw new AssertionError("Expected " + expected + ", got " + actual);
        }
    }

    private static void requirement(String id, boolean holds, int registered, int capacity, int actual) {
        if (!holds) {
            throw new AssertionError(id + " violated: reserve(" + registered + ", " + capacity + ") = " + actual);
        }
    }

    public static void policy(int registered, int capacity) {
        int actual = TicketPolicy.reserve(registered, capacity);
        // One assertion per requirement, instead of repeating the implementation's expression.
        requirement("REQ-001 bounds", actual >= 0 && actual <= capacity, registered, capacity, actual);
        if (registered == capacity) {
            requirement("REQ-003 sold out", actual == registered, registered, capacity, actual);
        } else {
            requirement("REQ-002 exactly one", actual - registered == 1, registered, capacity, actual);
        }
    }

    @FunctionalInterface
    private interface TransitionConsumer {
        void accept(int registered, int capacity);
    }

    private static void forEachBoundaryInput(TransitionConsumer consumer) {
        consumer.accept(0, 0);
        consumer.accept(0, 1);
        consumer.accept(1, 1);
        consumer.accept(2699, 2700);
        consumer.accept(2700, 2700);
        consumer.accept(0, Integer.MAX_VALUE);
        consumer.accept(1, Integer.MAX_VALUE);
        consumer.accept(Integer.MAX_VALUE - 1, Integer.MAX_VALUE);
        consumer.accept(Integer.MAX_VALUE, Integer.MAX_VALUE);
        for (int cap = 0; cap <= 100; cap++) {
            for (int count = 0; count <= cap; count++) {
                consumer.accept(count, cap);
            }
        }
    }

    private static void forEachPropertyInput(TransitionConsumer consumer) {
        Random random = new Random(42L);
        for (int i = 0; i < 10_000; i++) {
            int cap = random.nextInt(100_001);
            int count = i % 2 == 0 ? cap : random.nextInt(cap + 1);
            consumer.accept(count, cap);
        }
        for (int i = 0; i < 1_000; i++) {
            int cap = 1 + random.nextInt(Integer.MAX_VALUE);
            int count = i % 2 == 0 ? cap : random.nextInt(cap);
            consumer.accept(count, cap);
        }
    }

    public static void units() {
        forEachBoundaryInput(Checks::policy);
        System.out.println("PASS: unit/boundary checks (5160 transitions)");
    }

    public static void boundedProperties() {
        forEachPropertyInput(Checks::policy);
        System.out.println("PASS: 11000 seeded property samples (including full Java int range)");
    }

    public static void emitOracleVectors() {
        TransitionConsumer emit = (registered, capacity) ->
                System.out.println(registered + " " + capacity + " " + TicketPolicy.reserve(registered, capacity));
        forEachBoundaryInput(emit);
        forEachPropertyInput(emit);
    }

    public static void integration() {
        TicketInventory inventory = new TicketInventory(2);
        equal(new TicketInventory.Snapshot(0, 2), inventory.snapshot());
        equal(new TicketInventory.Reservation(true, 1, 2), inventory.reserve());
        equal(new TicketInventory.Reservation(true, 2, 2), inventory.reserve());
        equal(new TicketInventory.Reservation(false, 2, 2), inventory.reserve());
        equal(new TicketInventory.Snapshot(2, 2), inventory.snapshot());
        boolean rejected = false;
        try {
            new TicketInventory(-1);
        } catch (IllegalArgumentException ex) {
            rejected = true;
        }
        equal(true, rejected);
        System.out.println("PASS: application integration");
    }

    public static void concurrent() throws Exception {
        int contenders = 100;
        int capacity = 32;
        var inventory = new TicketInventory(capacity);
        var pool = Executors.newFixedThreadPool(16);
        CountDownLatch start = new CountDownLatch(1);
        try {
            List<Future<Boolean>> results = new ArrayList<>();
            for (int i = 0; i < contenders; i++) {
                results.add(pool.submit(() -> {
                    start.await();
                    return inventory.reserve().accepted();
                }));
            }
            start.countDown();
            int accepted = 0;
            for (Future<Boolean> result : results) {
                if (result.get(5, TimeUnit.SECONDS)) {
                    accepted++;
                }
            }
            equal(capacity, accepted);
            equal(new TicketInventory.Snapshot(capacity, capacity), inventory.snapshot());
        } finally {
            pool.shutdownNow();
        }
        System.out.println("PASS: concurrency (100 contenders, 32 accepted)");
    }

    private static HttpResponse<String> send(HttpClient client, URI uri, String method) throws Exception {
        return client.send(HttpRequest.newBuilder(uri)
                .timeout(Duration.ofSeconds(5))
                .method(method, HttpRequest.BodyPublishers.noBody()).build(),
                HttpResponse.BodyHandlers.ofString());
    }

    public static void http() throws Exception {
        try (TicketServer server = new TicketServer(0, 2);
             HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build()) {
            URI root = URI.create("http://127.0.0.1:" + server.port());
            equal(200, send(client, root.resolve("/tickets"), "GET").statusCode());
            equal(201, send(client, root.resolve("/tickets/reserve"), "POST").statusCode());
            equal(201, send(client, root.resolve("/tickets/reserve"), "POST").statusCode());
            equal(409, send(client, root.resolve("/tickets/reserve"), "POST").statusCode());
            equal("{\"registered\":2,\"capacity\":2}", send(client, root.resolve("/tickets"), "GET").body());
            equal(405, send(client, root.resolve("/tickets"), "POST").statusCode());
            equal(404, send(client, root.resolve("/tickets/unknown"), "GET").statusCode());
        }
        System.out.println("PASS: HTTP end-to-end (real loopback requests)");
    }

    public static void httpConcurrent() throws Exception {
        try (TicketServer server = new TicketServer(0, 16);
             HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build()) {
            URI root = URI.create("http://127.0.0.1:" + server.port());
            List<Future<HttpResponse<String>>> results = new ArrayList<>();
            for (int i = 0; i < 40; i++) {
                var request = HttpRequest.newBuilder(root.resolve("/tickets/reserve"))
                        .timeout(Duration.ofSeconds(10)).POST(HttpRequest.BodyPublishers.noBody()).build();
                results.add(client.sendAsync(request, HttpResponse.BodyHandlers.ofString()));
            }
            int accepted = 0;
            int soldOut = 0;
            for (var result : results) {
                int status = result.get(15, TimeUnit.SECONDS).statusCode();
                if (status == 201) {
                    accepted++;
                } else if (status == 409) {
                    soldOut++;
                } else {
                    throw new AssertionError("Unexpected HTTP status: " + status);
                }
            }
            equal(16, accepted);
            equal(24, soldOut);
            equal("{\"registered\":16,\"capacity\":16}", send(client, root.resolve("/tickets"), "GET").body());
        }
        System.out.println("PASS: concurrent HTTP E2E (40 requests, 16 accepted, 24 sold out)");
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && "--oracle".equals(args[0])) {
            emitOracleVectors();
            return;
        }
        units();
        boundedProperties();
        integration();
        concurrent();
        http();
        httpConcurrent();
    }
}
