package be.devoxx.pdd.domain;

/** One reservation transition, isolated from storage and HTTP. */
public final class TicketPolicy {
    private TicketPolicy() {
    }

    /*@ public normal_behavior
      @ requires 0 <= registered && registered <= capacity;
      @ assignable \nothing;
      @ ensures 0 <= \result && \result <= capacity;
      @ ensures registered < capacity ==> \result == registered + 1;
      @ ensures registered == capacity ==> \result == registered;
      @*/
    public static int reserve(int registered, int capacity) {
        return registered < capacity ? registered + 1 : registered;
    }
}
