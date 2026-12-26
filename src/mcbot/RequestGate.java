package mcbot;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.function.LongSupplier;

/** All AI entry points share bounded starts and pending requests. Mutated on the server thread. */
final class RequestGate {
    record Ticket(long id, UUID player, long generation) {}
    private final LongSupplier clock;
    private final ArrayDeque<Long> starts = new ArrayDeque<>();
    private final Map<Long, Ticket> pending = new HashMap<>();
    private long nextId, generation;
    private int perMinute = 20, perDay = 500, concurrent = 4;
    RequestGate() { this(System::currentTimeMillis); }
    RequestGate(LongSupplier clock) { this.clock = clock; }
    void configure(int minute, int day, int parallel) {
        perMinute = Math.clamp(minute, 0, 600);
        perDay = Math.clamp(day, 0, 100_000);
        concurrent = Math.clamp(parallel, 1, 32);
    }
    Ticket acquire(UUID player) {
        long now = clock.getAsLong();
        while (!starts.isEmpty() && now - starts.peekFirst() >= 86_400_000L) starts.removeFirst();
        long minuteCount = starts.stream().filter(t -> now - t < 60_000L).count();
        if (pending.size() >= concurrent || starts.size() >= perDay || minuteCount >= perMinute) return null;
        if (player != null && pending.values().stream().anyMatch(t -> player.equals(t.player()))) return null;
        Ticket ticket = new Ticket(++nextId, player, generation);
        pending.put(ticket.id(), ticket);
        starts.addLast(now);
        return ticket;
    }
    void invalidateAll() { generation++; }
    void invalidate(UUID player) {
        // Keep invalidated requests counted until their HTTP chain finishes.
        pending.replaceAll((k,t) -> player.equals(t.player()) ? new Ticket(t.id(), t.player(), -1) : t);
    }
    boolean complete(Ticket ticket) {
        Ticket current = pending.remove(ticket.id());
        return ticket.equals(current) && ticket.generation() == generation;
    }
    int pending() { return pending.size(); }
}
