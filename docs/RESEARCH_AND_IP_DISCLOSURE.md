# Technical disclosure: heterogeneous RTS/FPS session coupling (MIDDLE-EARTH)

**Purpose:** support **whitepaper drafting**, **scientific communication**, and **invention disclosure** workflows.  
**Not legal advice:** this file does not constitute a patent application or attorney work product. Maintain a parallel **invention record** (dated notebooks, commit hashes, contributor attribution) with qualified IP counsel.

**Canonical code:** `src/middleware_py/` in this repository. When this document and the implementation diverge, treat the **test suite** and **`docs/protocol-v1.md`** as the reconciliation targets, then update this disclosure.

---

## 1. Abstract (research framing)

Modern multiplayer titles usually segregate **first-person** and **top-down real-time strategy** experiences into separate executables and matchmaking pools. **MIDDLE-EARTH** specifies a **thin authoritative middleware** that sits **between heterogeneous game clients** as the **integration layer**: each engine keeps its native renderer and netcode where appropriate, while **one** middleware session owns the **coupled** grid state those adapters feed and observe. Transport is **line-delimited JSON** over **TCP**. Commanders (RTS) and operators (FPS) share one **monotonic tick**, one **session identifier**, and one **roster-visible** match state, while preserving **role-differentiated kinematics** (gradual cardinal pathing vs. cell-local placement).

**Engineering roadmap (product framing):** early work leans on **Doom ecosystem** source ports and assets as a **rich but tractable** baseline to stress adapters, roster semantics, and tick coupling **until** a **robust, engine-agnostic framework** (discovery, auth, schema versioning, multiple simultaneous game profiles) is in place. Doom is a **convenience for integration testing**, not the architectural endpoint.

---

## 2. Problem statement

- **Heterogeneous clients:** two distinct input metaphors must attach to **one** consistent world state without forked “shadow” simulations.
- **Fairness and auditability:** cross-role interactions (combat, line-of-sight approximations on a grid, shared pings) require a **single authority** and ordered application of inputs.
- **Integration cost:** game engines differ; a **minimal wire protocol** reduces coupling compared to embedding one engine inside another.

---

## 3. System architecture

### 3.1 Components

| Component | Responsibility |
|-----------|------------------|
| **`AuthoritativeServer`** (`simulation.py`) | World model: entities, teams, walls, combat rules, tick advance, RTS path integration. |
| **`TeamTopology`** (`topology.py`) | Maps `(role, team)` joins to **slot-backed entities** (one RTS seat per team, N FPS seats). |
| **`LocalGameServer`** (`transport_tcp.py`) | TCP sessions, join lifecycle, broadcast of `state`, optional background sim ticks. |

### 3.2 Data flow (integration layer between engines)

Each **game executable** connects only to **MIDDLE-EARTH** for the hybrid session; games do not need a direct peer-to-peer contract with each other.

```mermaid
flowchart LR
  subgraph clients [Game clients no direct coupling]
    RTS[RTS game client]
    FPS[FPS game client]
  end
  MW[LocalGameServer integration hub]
  SIM[AuthoritativeServer]
  RTS -->|JSON lines| MW
  FPS -->|JSON lines| MW
  MW --> SIM
  SIM --> MW
  MW -->|state + roster| RTS
  MW -->|state + roster| FPS
```

### 3.3 Session integrity fields

- **`session_id`:** UUID scoped to the server process lifetime; binds all `welcome` and `state` messages to one match instance.
- **`roster`:** live enumeration of connected humans with **role** and **entity** binding—supports session UI, replay alignment, and downstream anti-cheat or telemetry correlation.

---

## 4. Novelty-oriented technical points (for counsel / reviewers)

The following are **engineering descriptions**, not patent claims. Counsel must construe novelty and eligibility under applicable law.

1. **Unified tick coupling:** RTS path integration and FPS instantaneous cell moves are applied on the **same** `advance_tick` timeline, yielding a single reproducible event ordering for mixed-role matches.
2. **Topology-constrained heterogeneous join:** deterministic assignment of human clients to **pre-seeded entity slots** by `(role, team)` prevents role collision (e.g., two RTS commanders on one team) without dynamic entity creation at join time.
3. **Cross-role tactical channel:** `PING_MAP` records **issuer role** and appears in **authoritative snapshots** (bounded tail), enabling shared awareness loops between commander and operator UIs.
4. **Combat policy factoring:** directed damage vs. splash damage use **explicit, independent** ally-damage flags (`friendly_fire` vs. `splash_hits_allies`), avoiding ambiguous coupling when a primary hit is blocked.

---

## 5. Reproducibility and benchmarks (suggested for publications)

- **Deterministic grid:** fixed `GRID_W`, `GRID_H`, and `MAP_WALLS` in `simulation.py` (parameterize in future work for papers comparing scaling).
- **Tests:** `tests/test_regression_gameplay.py` (mechanics), `tests/test_transport_session.py` (session/roster wire behavior).
- **Metrics candidates:** tick latency distribution, bytes per `state` broadcast, roster size vs. bandwidth, action validation rejection rates under load.

---

## 6. Document change log (keep updated for filings)

| Date (UTC) | Repository revision (git SHA) | Summary |
|------------|-------------------------------|---------|
| 2026-04-11 | *(run `git rev-parse HEAD` on the releasing commit and paste here)* | Initial in-repo disclosure: `session_id`, `roster` on `welcome`/`state`, `pings` tail in `snapshot`, `docs/protocol-v1.md`. |
| 2026-04-11 | *(same)* | Real-engine bridge prototypes: GZDoom ZScript telemetry PK3, Python FPS bridge, Spring LuaSocket RTS widget stub, `docs/INTEGRATION_REAL_GAMES.md`. |
| 2026-04-11 | *(same)* | Rust `me-doom-rts`: WAD lump reader + ME RTS TCP client; design note `docs/DOOM_SOURCE_RUST_RTS.md` (data-level vs GPL engine port). |
| 2026-04-11 | *(same)* | Disclosure text: ME as **integration hub between game clients**; Doom/source ports as **interim testbed** toward multi-game framework (`README`, integration + protocol docs). |

**Procedure for updates:** when altering middleware semantics, (1) update **`docs/protocol-v1.md`**, (2) extend tests, (3) append a row above with SHA and summary, (4) add **`CHANGELOG.md`** entry.

---

## 7. Related documentation

- `docs/protocol-v1.md` — normative wire format.
- `docs/INTEGRATION.md` — engine adapter strategies.
- `README.md` — install/run and linkage to external monorepo specs if applicable.
