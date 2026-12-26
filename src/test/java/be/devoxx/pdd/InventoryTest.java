package be.devoxx.pdd;

import org.junit.jupiter.api.Test;

class InventoryTest {
    @Test
    void integration() {
        Checks.integration();
    }

    @Test
    void concurrentRequests() throws Exception {
        Checks.concurrent();
    }
}
