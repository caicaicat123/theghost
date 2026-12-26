package mcbot;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;
public final class RequestGateTest {
    private static int checks;
    private static void check(boolean value) { if (!value) throw new AssertionError("check " + (checks+1)); checks++; }
    public static void main(String[] args) {
        AtomicLong now = new AtomicLong(1_000_000L);
        RequestGate gate = new RequestGate(now::get);
        UUID a = UUID.randomUUID(), b = UUID.randomUUID();
        gate.configure(2, 4, 2);
        var t = gate.acquire(a);
        check(t != null);
        check(gate.acquire(a) == null);
        var u = gate.acquire(b);
        check(u != null);
        check(gate.acquire(null) == null);
        gate.invalidate(a);
        check(gate.pending() == 2);
        check(!gate.complete(t));
        check(gate.complete(u));
        check(gate.acquire(a) == null); // minute cap survives quit
        now.addAndGet(60_001);
        var v = gate.acquire(a);
        check(v != null);
        gate.invalidateAll();
        check(!gate.complete(v)); // config reload invalidates reply
        var w = gate.acquire(null);
        check(w != null);
        check(gate.complete(w));
        now.addAndGet(60_001);
        check(gate.acquire(b) == null); // daily cap
        now.addAndGet(86_400_001);
        check(gate.acquire(b) != null);
        gate.configure(0, 0, 1);
        check(gate.acquire(null) == null); // explicitly disable API
        check(!gate.complete(w)); // duplicate completion never accepted
        System.out.println("PASS: " + checks + " request gate checks");
    }
}
