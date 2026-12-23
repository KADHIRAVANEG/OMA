# Independent offer schedule and writer-stall control

The [incremental Linux-local acquisition](pilot-local-stream-acquisition.md)
queues one message per direction and records both before advancing. This
establishes that its retained file path works. It is a completion-coupled
control: an ordinary writer stall postpones the next offers. It cannot
show whether the collector can maintain an independently offered rate.

This distinction has precedent in [Schroeder, Wierman and Harchol-Balter,
NSDI 2006](https://www.usenix.org/legacy/event/nsdi06/tech/full_papers/schroeder/schroeder.pdf),
abstract and section 2. Their workload studies concern whether arrivals
depend on previous completions, not OMA's storage or traffic capacity.

## Frozen application offer roster

For a fixed-period experimental profile, declare a half-open interval
[start, end), period, first sequence and inclusive late tolerance smaller
than one period. Each scheduled sequence has one due time. A bounded
application-attempt timestamp must fit between that due time and its late
limit, also strictly inside the original interval, to count as definitely
on time. Disjoint bounds establish an out-of-tolerance attempt; overlap
is unresolved. Retain attempts outside the interval rather than truncating
the planned denominator. Duplicate or out-of-roster attempt identities
are rejected.

The audit consumes one direction and one scope on an independently
declared common timebase. Its caller must check that identity and positive
collection coverage separately. It reports missing attempt witnesses (not
inferred send failures) and definite/possible in-window counts **among
observed attempts**, not bounds on unrecorded attempts. It demonstrates
the schedule only when every planned sequence has a certainly on-time
witness and attempt collection is known complete. Attempt timing is not a
syscall return, wire transmission, receiver delivery or power observation.

## Invented stall control

```sh
PYTHONPATH=src python -m oma.pilot_offer_schedule
```

A 100 ms window schedules one offer every 100 microseconds, zero
late tolerance in this exact arithmetic example, starting at zero.
A hypothetical writer cannot drain between 40 and 44 ms. Compare
three constructed traces with identical 1,000 planned sequences:

| Offer behavior | Eventual attempts | Attempted in original interval | On schedule | Schedule demonstrated |
| --- | ---: | ---: | ---: | --- |
| Coupled, no catch-up | 1,000 | 960 | 400 | No |
| Pause then send held records immediately | 1,000 | 1,000 | 960 | No |
| Independent scheduled attempts | 1,000 | 1,000 | 1,000 | Yes (synthetic only) |

The first case shifts every post-stall attempt by 4 ms; the last moves
to 103.9 ms. The second case restores the total with a burst of held
records at 44 ms, but not the original schedule. The independent case
continues to offer the 40 due records inside the pause. Under a separate
invented assumption of an initially empty holding queue with 16 slots
and no drain for the entire pause, 16 could remain pending and 24 would
be refused at that model's recorder boundary. This is not a Linux socket
queue simulation or a physical loss prediction. No actual packets,
stall, device, or acquisition rate was measured here.

For a loaded rehearsal, use an independent planned offer roster and
record application-attempt timestamps separately from send returns and
receiver/writer outcomes. Avoid silently delaying offers with recorder
writes or changing the window when the sender falls behind. Label
known local queue refusal as such; unknown retention or missing sender
evidence cannot be reclassified as physical link loss. The existing
[burst envelope](pilot-sender-burst.md) is complementary: an observed
peak does not by itself verify the intended schedule. The coupled local
spool remains a valid file-path check within its own scope.

For an actual bounded fixed-schedule local rehearsal with a paused collector, see [independent local acquisition](pilot-local-independent-acquisition.md).
