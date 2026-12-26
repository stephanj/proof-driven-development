package be.devoxx.pdd.application;

import be.devoxx.pdd.domain.TicketPolicy;

/** In-memory inventory for ONE JVM. Monitor serializes read/decide/write. */
public final class TicketInventory {
    private final int capacity;
    private int registered;

    public TicketInventory(int capacity) {
        if (capacity < 0) {
            throw new IllegalArgumentException("capacity must be nonnegative");
        }
        this.capacity = capacity;
    }

    public synchronized Reservation reserve() {
        int previous = registered;
        registered = TicketPolicy.reserve(registered, capacity);
        return new Reservation(registered > previous, registered, capacity);
    }

    public synchronized Snapshot snapshot() {
        return new Snapshot(registered, capacity);
    }

    public record Reservation(boolean accepted, int registered, int capacity) {
    }

    public record Snapshot(int registered, int capacity) {
    }
}
