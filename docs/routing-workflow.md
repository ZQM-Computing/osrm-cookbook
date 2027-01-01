# OSRM routing workflow: extract, profile, serve, validate

> **Evidence boundary.** This page is design guidance written from the
> upstream OSRM model. It is not runtime-validated in this repository: the
> only runnable pattern here is the offline route-summary fixture in
> `examples/pattern.py`, which needs no OSRM binary, Docker, or network.
> Treat every command below as a starting point to verify against the exact
> OSRM release you pin, on a small extract, before serving real queries.

## The pipeline in one view

OSRM does not route directly on a raw OpenStreetMap file. A regional extract
(`.osm.pbf`) is first preprocessed into a routing graph, and the server then
answers queries from that graph in memory. The profile you choose at
preprocessing time (for example the stock `car.lua`, `bicycle.lua`, or
`foot.lua` profiles) decides which ways are routable, their speeds, turn
restrictions, and access rules. Changing the profile means re-running
preprocessing; there is no per-request profile switch on a single dataset.
If you need car, bicycle, and foot routing, run three preprocessed datasets,
usually as three server processes or containers behind one reverse proxy.

Two preprocessing algorithms are supported. Multi-Level Dijkstra (MLD) uses
`osrm-extract`, then `osrm-partition`, then `osrm-customize`, and the server
is started with `--algorithm mld`. Contraction Hierarchies (CH) uses
`osrm-extract`, then `osrm-contract`, and the server is started with
`--algorithm ch`. MLD generally preprocesses faster, supports live traffic
updates through customization, and is the usual default for new deployments.
CH can answer some query types faster but bakes more into the graph. Mixing
artifacts from the two pipelines, or serving an MLD dataset with the CH flag,
is a classic first-deployment failure: keep each dataset in its own directory
named for region, profile, algorithm, and extract date.

## Preparing a dataset

Start with the smallest extract that covers your area of interest, from a
source whose license and update cadence you have recorded. OpenStreetMap data
is available under the Open Database License; attribution and share-alike
obligations follow the data into derived routing products, so record the
extract source, region, download date, and checksum alongside the dataset.

```bash
osrm-extract -p /opt/osrm/profiles/car.lua region.osm.pbf
osrm-partition region.osrm
osrm-customize region.osrm
osrm-routed --algorithm mld --port 5000 region.osrm
```

Preprocessing memory scales with extract size and profile complexity; a
country-scale car graph needs several gigabytes of RAM, and the server holds
the graph in memory (or memory-mapped) for its whole lifetime. Size the host
for the graph plus headroom, and watch resident memory during the first load
rather than trusting the `.osrm` file size on disk. Rebuilds are how map
updates arrive: schedule a fresh extract, preprocess beside the live dataset,
smoke-test the new server on a spare port, then swap traffic. Never overwrite
the files a running server has open.

## Querying correctly

Coordinates in every OSRM URL are `longitude,latitude` pairs, in that order,
separated by semicolons. Swapped coordinates are the most common integration
bug, and they often still "work" by snapping to some road near the wrong
place on Earth, so validate with a known pair whose expected distance you
can sanity-check. The main services are:

- `route` — fastest path through two or more waypoints, with optional
  `overview`, `steps`, `annotations`, `alternatives`, and `geometries`
  (`polyline`, `polyline6`, or `geojson`) parameters.
- `table` — a duration and/or distance matrix between sources and
  destinations; cost grows with the product of the two lists.
- `nearest` — snap a coordinate to the nearest routable segment.
- `match` — snap a GPS trace to the road network (map matching), with
  timestamps and radiuses per point.
- `trip` — order a set of waypoints into an efficient round trip.

Use `bearings` and `radiuses` when the approach direction matters, for
example a vehicle already travelling on a divided road, and check the
`waypoints` array in the response: each entry reports where the input
coordinate actually snapped, including the snap distance. A large snap
distance usually means the coordinate is off-network, the extract does not
cover it, or the profile excludes the nearby ways (a footpath in a car
graph). Response `code` values such as `NoSegment` and `NoRoute` are normal
answers, not server errors; handle them distinctly from HTTP failures, and
log the input coordinates when they occur so coverage gaps are visible.

Distances are metres and durations are seconds. Durations come from profile
speeds, not live traffic, unless you feed traffic data through the
customization step, so present them as modelled estimates. The offline
fixture in this repository mirrors exactly this contract: it reads a route
object's `distance` and `duration` and counts legs from the waypoint list,
which is the shape your client code should parse defensively, tolerating
missing optional fields rather than assuming every parameter you sent was
honoured.

## Validation before you trust it

Build a small golden set: five to ten origin/destination pairs with known
road distances from an independent source, one pair that must fail with
`NoRoute` (for example across a ferry-only gap in a car graph), and one
coordinate deliberately outside the extract. Re-run the set after every
extract rebuild, profile edit, or OSRM upgrade, and record the dataset
identity with the results. Check that alternatives, when requested, are
genuinely different routes rather than trivial variants, and that a `table`
request with asymmetric sources and destinations returns the matrix shape
your code expects, because transposed matrices pass casual inspection and
fail downstream.

## Failure modes and security

The usual failures are stale extracts presented as current, profile edits
that silently drop a road class, memory exhaustion during preprocessing of a
larger region, and clients hammering `table` with unbounded coordinate
lists. OSRM itself provides no authentication, rate limiting, or TLS. Bind
it to loopback or a private network and put a reverse proxy in front for
anything wider: enforce request size and coordinate-count limits there, add
timeouts, cache identical route queries if your workload repeats them, and
do not log precise user origin/destination pairs longer than you need them,
since routing queries are location data. Pin the OSRM image or release,
record the profile files under version control with your changes diffed
against stock, and keep the extract provenance next to the dataset so a
routing answer can always be traced to the map it came from.
