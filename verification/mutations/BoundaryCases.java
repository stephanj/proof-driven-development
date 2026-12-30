import be.devoxx.pdd.domain.TicketPolicy;

/** Expected outputs come directly from REQ-001..003, independently of Lean. */
public final class BoundaryCases {
    public static void main(String[] args) {
        int max = Integer.MAX_VALUE;
        int[][] cases = {{0, 0, 0}, {2699, 2700, 2700}, {2700, 2700, 2700},
                         {max - 1, max, max}, {max, max, max}};
        boolean failed = false;
        for (int[] row : cases) {
            int actual = TicketPolicy.reserve(row[0], row[1]);
            System.out.printf("%d %d %d%n", row[0], row[1], actual);
            if (actual != row[2]) {
                System.err.printf("MISMATCH: reserve(%d, %d) expected %d, got %d%n",
                                  row[0], row[1], row[2], actual);
                failed = true;
            }
        }
        if (failed) {
            System.exit(1);
        }
    }
}
