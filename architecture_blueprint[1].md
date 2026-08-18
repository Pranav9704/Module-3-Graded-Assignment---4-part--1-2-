# Architecture Blueprint — Cloud, Security & IoT Deployment

This describes how the scheduler and Banker's-Algorithm engine from
Part 1 would actually get deployed across the three zones and the
central Smart City Operations dashboard. Part 1 is the fixed compute
core everything here wraps around — nothing in this document changes
what that engine does, only how it's reached, secured, and connected.

## 1. Distributed architecture and communication plan

**Choice: Hybrid.**

Each zone runs its own instance of the scheduler and Banker's-Algorithm
engine from Part 1 as a local client-server system — the zone's
sensors and devices are clients feeding jobs into that zone's engine,
which acts as the server making scheduling and safety-check decisions.
On top of that, the three zone controllers and the central dashboard
form a second client-server relationship, with the dashboard as the
server that zones report to. The hybrid part is the failover path: if
the dashboard is unreachable, zone controllers can relay a public-safety
alert to a neighboring zone controller peer-to-peer, which then forwards
it once its own dashboard connection is up.

Justification, using three of the required criteria:

- **Fault tolerance** — a pure client-server design means if the
  dashboard goes down, every zone is blind until it comes back. The P2P
  relay path means a Zone-A alert can still reach the dashboard via
  Zone-B or Zone-C's connection, so there's no single failure that takes
  out alerting city-wide.
- **Single point of failure** — for the same reason, the dashboard isn't
  a hard dependency for the one thing that actually needs to always get
  through (safety alerts), even though it remains the primary path for
  everything else.
- **Scalability** — each zone's local engine scales independently (Zone-B
  can run a busier job queue than Zone-C without either affecting the
  other), and the dashboard only has to scale to handle three zone
  connections plus operator traffic, not every individual sensor.

**Data flow (a): real-time public-safety alert, zone controller → dashboard.**
Asynchronous, over **MQTT**. An alert has to get out the moment it's
generated, from a device that may be on a constrained connection, and
the sender shouldn't have to block waiting on a full request/response
round trip. MQTT's publish/subscribe model with QoS delivery guarantees
fits that — the zone controller publishes once and moves on, and MQTT's
QoS 1 or 2 setting makes sure the dashboard actually receives it even
over a flaky link.

**Data flow (b): full day's sensor log upload for archival.**
Synchronous, over **HTTPS**. This is a large, non-urgent bulk transfer
where what matters is that the whole file arrives intact and the zone
controller gets confirmation it landed before it clears local storage.
A synchronous HTTPS PUT/POST gives that confirmation in the response
itself, and HTTPS's reliable, ordered delivery (built on TCP) is exactly
what a multi-megabyte log upload needs — MQTT's small-message model
isn't a good fit for this size or urgency profile.

## 2. VPC network boundary for the three zones

**Choice: one VPC per zone** (Zone-A VPC, Zone-B VPC, Zone-C VPC), each
peered individually to a fourth, central Operations VPC that hosts the
dashboard — not peered to each other.

This is justified by two properties of VPCs specifically:

- **Logical isolation** — each zone gets its own private IP address
  space and its own route table. Zone-A's engine and devices simply have
  no network path to Zone-B's resources by default; isolation is the
  starting state, not something bolted on afterward.
- **Customizability** — Zone-B, say, might have more sensor traffic and
  need looser inbound rules for its device fleet than Zone-C. Separate
  VPCs let each zone tune its own security groups and NACLs to its own
  device mix without those settings leaking into or being constrained by
  the other zones.

**The specific control that stops Zone-A from reaching Zone-B directly:**
Zone-A's VPC route table simply has no route entry for Zone-B's CIDR
block — there's no peering connection between the two zone VPCs at all,
only each zone-to-Operations peering. Even if that were misconfigured,
Zone-A's security group only permits inbound traffic from the Operations
VPC's CIDR range, so traffic claiming to come from Zone-B would be
dropped at the security group regardless. (The dashboard application
itself only ever sees traffic after it's already cleared this boundary,
so it isn't what's doing the enforcing here — the route table and
security group are.)

## 3. Network-security objectives and controls

| Objective | Control / technology | How it defends this platform |
|---|---|---|
| Protect sensitive data | AES-256 encryption at rest (KMS-managed keys) | The job queue and scheduler state that Part 1's engine holds on each zone controller's disk is encrypted, so a stolen or improperly decommissioned disk doesn't expose zone operations data. |
| Authentication | Mutual TLS (device certificates) | Every sensor and zone controller authenticates with a client certificate before it can publish anything, so the engine only ever ingests jobs from devices it can actually verify. |
| Authorization | IAM role-based access control | Each identity (Zone Operator, Dashboard Admin, Auditor, device service account — see the table below) only gets the specific actions its role needs, so a compromised low-privilege account can't touch another zone's engine or reconfigure scheduling. |
| Prevent cyber attacks | Web Application Firewall on the dashboard's public endpoint | Filters malicious request patterns (injection attempts, malformed payloads) before they ever reach the dashboard's application logic or get relayed back into a zone's engine. |
| Secure communication | TLS 1.2+ everywhere (HTTPS for uploads, MQTT-over-TLS on port 8883 for alerts) | Both data flows from Task 9 travel encrypted end-to-end, so a network-level eavesdropper on either channel can't read alert content or log contents in flight. |
| Ensure availability | Auto-scaling plus multi-AZ deployment for the dashboard, with a managed DDoS protection service in front of it | Keeps the dashboard reachable under load or attack, and since zone engines keep running locally regardless (per Task 9's hybrid design), a dashboard availability incident doesn't stop scheduling from happening — only reporting. |

## 4. IAM roles and data-state protection

### IAM role table

| Role | Permission set |
|---|---|
| Zone Operator | Read/write access to their own zone's job queue and scheduler configuration (their zone's instance of Part 1's engine only). Can trigger a rescheduling run. No access to other zones' data, no IAM management rights. |
| City Dashboard Admin | Read-only access to the aggregated view across all three zones' engine outputs (schedules, Banker's Algorithm safety results, alerts). Can acknowledge and route alerts. Cannot modify any zone's underlying job list or scheduler settings. |
| Auditor | Read-only access to audit logs and historical Banker's Algorithm safety-check records across all zones. No write access anywhere in the system, and sessions are time-limited. |
| Sensor/Device service account | Write-only access to push telemetry into its own zone's engine ingestion queue. Cannot read any data back, and has no dashboard access at all. |

### Data-state protection map

- **At rest** — the JOBS list and scheduler state Part 1's engine keeps
  on a zone controller's local disk is protected with AES-256
  encryption, keys managed centrally so a lost or stolen controller
  doesn't leak job data.
- **In transit** — a public-safety alert traveling from a zone
  controller to the dashboard (Task 9's flow (a)) is protected by
  MQTT-over-TLS, so the alert content can't be read or tampered with on
  the wire.
- **In use** — while the Banker's Algorithm safety check is actually
  running in memory on a zone controller, evaluating the
  Available/Allocation/Need matrices, it's protected by running the
  engine process in a restricted, sandboxed execution context (minimal
  process privileges, no unnecessary access to other processes' memory)
  so a compromised neighboring process on the same host can't read the
  in-progress calculation.

## 5. IoT connectivity and architecture layers

### Sensor/device types and their communication technology

- **Traffic-camera trigger** → **Wi-Fi**. These are fixed, mains-powered
  units at intersections that occasionally need to send image snippets,
  so power isn't the constraint — bandwidth is, and Wi-Fi's short range
  is fine since the camera and its access point are meters apart.
- **Environmental sensor** (air quality / temperature, scattered
  through a zone) → **LoRaWAN**. These are battery-powered, need to run
  for years without a service visit, and only send small readings
  infrequently — LoRaWAN's long range and very low power draw fits that
  far better than anything needing frequent radio activity.
- **Wearable public-safety device** → **5G**. This one moves around the
  city with an officer, needs low-latency delivery for anything
  safety-related, and can't rely on a fixed local access point the way
  the other two devices can — 5G's wide-area coverage and mobility
  support is the only option here that keeps working as the wearer
  moves between zones.

### IoT architecture layers mapped to this platform

| Layer | This platform's component |
|---|---|
| Physical Environment | The actual streets, intersections, and public spaces of Zone-A, Zone-B, and Zone-C where sensors are physically installed. |
| Perception/Device | The sensors and wearables themselves — traffic-camera triggers, environmental sensors, public-safety wearables. |
| Gateway | Each zone's local edge gateway, which speaks Wi-Fi/LoRaWAN/5G to the devices in that zone and translates their data into MQTT/HTTPS for the trip upstream. |
| Network Communication | The VPC-connected network path (Task 2) carrying MQTT and HTTPS traffic from each zone's gateway to the cloud. |
| Cloud Platform | **The scheduler and Banker's-Algorithm engine from Part 1** — this is where incoming sensor-driven jobs actually get scheduled (FCFS/SJF/SRTF/RR/Priority), synchronized safely (Peterson's Algorithm), and checked for safe resource allocation (Banker's Algorithm). |
| Application | The Smart City Operations dashboard, where operators, admins, and auditors view engine output and act on alerts. |

## 6. Threats and mitigations

- **DDoS against the dashboard's public endpoint.** A flood of requests
  aimed at taking the dashboard offline. Mitigated by the managed DDoS
  protection service and auto-scaling from Task 3's availability
  control, backed up by the fact that zone engines keep scheduling
  locally even if the dashboard is temporarily overwhelmed.
- **Spoofed sensor injecting false readings** (e.g. a fake environmental
  sensor claiming a fabricated air-quality spike to trigger a false
  alert). Mitigated by the mutual TLS device authentication from Task 3
  — an unauthenticated device simply can't publish into a zone's
  ingestion queue in the first place.
- **A compromised or hijacked device attempting lateral movement into
  another zone's network** (e.g. a hijacked wearable trying to reach
  Zone-B's engine after being compromised in Zone-A). Mitigated by the
  VPC-level isolation from Task 2 — there's no route between zone VPCs
  for the traffic to even follow, and the destination zone's security
  group would drop it regardless of where it claimed to originate.
