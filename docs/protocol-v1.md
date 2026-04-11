# MIDDLE-EARTH wire protocol (v1)

**Status:** normative for this repository (`middle-earth`, import `middleware_py`).  
**Role:** **integration-layer** contract between **heterogeneous game clients** (each adapter speaks only to this server for the coupled session).  
**Transport:** TCP; each message is one JSON object serialized without interior newlines, terminated by a single `\n` (UTF-8).  
**Authority:** the server process owns simulation time, topology assignment, and combat legality.

Revision history for this document should be recorded in `CHANGELOG.md` and in `docs/RESEARCH_AND_IP_DISCLOSURE.md` when behavior or semantics change.

---

## 1. Session model

- One running `LocalGameServer` instance defines a **multiplayer session**.
- Each session has a stable UUID string **`session_id`**, generated at server construction time and repeated on every `welcome` and `state` message.
- **Heterogeneous participants:** clients may join as **RTS** (one commander slot per team) or **FPS** (multiple infantry slots per team). All share the same authoritative tick stream and entity state.
- **`roster`:** an array describing every **currently connected** human client (`client_id`, `role`, `team`, `entity_id`). The roster is included in `welcome` (after the joining client is registered) and in every `state` broadcast so engines can render lobby/hud parity and attach security or analytics hooks.

---

## 2. Client → server messages

### 2.1 `join` (required first)

```json
{"type":"join","client_id":"<unique string>","role":"RTS","team":"alpha"}
```

- **`role`:** `RTS` or `FPS` (case-insensitive on input; echoed canonically uppercase).
- **`team`:** `alpha` or `beta` (case-insensitive on input; stored lowercase).
- **Success:** server responds with a single `welcome` line, then a `state` broadcast to all connected clients (including the new joiner).
- **Failure:** `reject` with a human-readable `reason`.

### 2.2 `action`

```json
{"type":"action","action_type":"MOVE_TO","payload":{"target":[x,y],"preserve_facing":false}}
```

- Only the **owning** `client_id` (bound at join to `entity_id`) may issue actions for that entity; others are rejected in simulation with `NOT_OWNER`.
- **`action_type`** values (enum names): `MOVE_TO`, `ATTACK_ENTITY`, `SET_FACING`, `SET_YAW`, `HOLD_POSITION`, `RELEASE_HOLD`, `PING_MAP`.
- Grid coordinates **`target`** / **`point`** may be JSON arrays `[x,y]`; the server coerces to integer cell indices.

**Notable semantics**

- **RTS `MOVE_TO`:** sets a path goal; position advances along cardinal steps on **simulation ticks** (see §4).
- **FPS `MOVE_TO`:** teleports the entity to the target cell on the tick that processes the action (subject to bounds, walls, occupancy), unless blocked.
- **`ATTACK_ENTITY`:** directed damage and optional Manhattan **splash**; primary hit and splash obey **independent** ally-damage policies (see `simulation.py` header comments and regression tests).
- **`PING_MAP`:** records a map ping with issuing **role** and tick; latest pings are exposed in snapshots (bounded tail; see §3).

### 2.3 `ping`

```json
{"type":"ping"}
```

Server responds with `{"type":"pong"}` on the same connection (transport keepalive, distinct from `PING_MAP`).

---

## 3. Server → client messages

### 3.1 `welcome`

```json
{
  "type":"welcome",
  "session_id":"<uuid>",
  "client_id":"…",
  "role":"RTS",
  "team":"alpha",
  "entity_id":"rts-alpha",
  "roster":[{"client_id":"…","role":"…","team":"…","entity_id":"…"}],
  "topology":{
    "rts_per_team":1,
    "fps_per_team":2,
    "teams":["alpha","beta"]
  }
}
```

### 3.2 `state`

```json
{
  "type":"state",
  "session_id":"<uuid>",
  "reason":"<string>",
  "roster":[…],
  "you":{"client_id":"…","role":"…","team":"…","entity_id":"…"},
  "snapshot":{…}
}
```

### 3.3 `snapshot` object (inside `state`)

| Field | Meaning |
|--------|---------|
| `tick` | Monotonic integer simulation tick after processing. |
| `entities` | Sorted list of entity records: `id`, `owner`, `role`, `team`, `pos`, `facing`, `yaw_deg`, `hp`, `hold`. |
| `pings` | Tail of recent `PING_MAP` events: `{role, point:[x,y], tick}` (length capped by `AuthoritativeServer.SNAPSHOT_PING_TAIL`). |
| `last_event` | Optional string summarizing the latest simulation log line. |

### 3.4 `reject` / `error`

```json
{"type":"reject","reason":"…"}
{"type":"error","reason":"…"}
```

---

## 4. Unified tick timeline

1. **Player-driven tick:** when one or more `action` messages are processed, the server calls `advance_tick` with those actions, increments the global tick, applies actions, then advances RTS pathing.
2. **Background tick:** `LocalGameServer` may run `SIM_TICK_HZ` periodic ticks with an empty action list so RTS units continue moving between player inputs.

All roles observe the same **`snapshot.tick`** ordering—this is the **single timeline** that couples RTS commanders and FPS operators in one match.

---

## 5. Integration notes

Engine adapters should:

1. Map local units to **`entity_id`** and issue **`join`** once per human.
2. Drive rendering from **`state.snapshot`**, and session UI from **`session_id`** + **`roster`**.
3. Treat **`pings`** as shared tactical annotations visible to both RTS and FPS clients unless a product layer filters them.

For engine-specific adapter strategies, see `INTEGRATION.md`.
