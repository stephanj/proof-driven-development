package be.devoxx.pdd.application;

import be.devoxx.pdd.domain.TicketPolicy;

/** In-memory inventory for ONE JVM. Monitor serializes read/decide/write. */
public final class TicketInventory {
    private /*@ spec_public @*/ final int capacity;
    private /*@ spec_public @*/ int registered;
    //@ public invariant 0 <= registered && registered <= capacity;

    /*@ public normal_behavior
      @ requires capacity >= 0;
      @ ensures this.capacity == capacity && registered == 0;
      @ also public exceptional_behavior
      @ requires capacity < 0;
      @ signals_only IllegalArgumentException;
      @*/
    public TicketInventory(int capacity) {
        if (capacity < 0) {
            throw new IllegalArgumentException("capacity must be nonnegative");
        }
        this.capacity = capacity;
    }

    /*@ public normal_behavior
      @ assignable registered;
      @ ensures \old(registered) < capacity ==> registered == \old(registered) + 1;
      @ ensures \result.accepted <==> \old(registered) < capacity;
      @ ensures \old(registered) == capacity ==> registered == \old(registered);
      @*/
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
