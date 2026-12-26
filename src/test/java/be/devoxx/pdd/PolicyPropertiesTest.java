package be.devoxx.pdd;

import net.jqwik.api.ForAll;
import net.jqwik.api.Property;
import net.jqwik.api.constraints.IntRange;

class PolicyPropertiesTest {
    @Property(tries = 2000, seed = "42")
    void maintainsContract(
            @ForAll @IntRange(min = 0, max = 100000) int capacity,
            @ForAll @IntRange(min = 0, max = 100000) int sample) {
        Checks.policy(sample % (capacity + 1), capacity);
        Checks.policy(capacity, capacity);
    }
}
