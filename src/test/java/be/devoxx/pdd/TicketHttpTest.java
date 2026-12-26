package be.devoxx.pdd;

import org.junit.jupiter.api.Test;

class TicketHttpTest {
    @Test
    void endToEnd() throws Exception {
        Checks.http();
    }

    @Test
    void simultaneousHttpRequests() throws Exception {
        Checks.httpConcurrent();
    }
}
