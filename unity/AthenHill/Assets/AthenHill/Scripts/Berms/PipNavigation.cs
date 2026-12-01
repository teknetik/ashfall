using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
    /// Bounded local A* over real floor and capsule clearance. No baked city regeneration or unsafe wall shortcuts.
    public static class PipNavigation
    {
        const float Cell = .65f, Radius = .22f;
        const int Width = 29, Centre = Width / 2;
        // Endpoints are sphere centres, including clearance for the extended chassis.
        const float UpperCentre = 1.36f;
        public static bool Occupied(Vector3 feet, int mask) => Physics.CheckCapsule(
            feet + Vector3.up * .41f, feet + Vector3.up * UpperCentre, Radius, mask, QueryTriggerInteraction.Ignore);

        public static bool Floor(Vector3 p, int mask, out Vector3 ground)
        {
            if (Physics.Raycast(p + Vector3.up * .65f, Vector3.down, out var hit, 1.55f, mask, QueryTriggerInteraction.Ignore)
                && hit.normal.y > .60f)
            { ground = hit.point; return true; }
            ground = default; return false;
        }
        public static bool Segment(Vector3 a, Vector3 b, int mask)
        {
            Vector3 delta = b - a; delta.y = 0; float distance = delta.magnitude;
            if (distance > .01f && Physics.CapsuleCast(a + Vector3.up * .41f, a + Vector3.up * UpperCentre, Radius,
                delta / distance, distance + .03f, mask, QueryTriggerInteraction.Ignore)) return false;
            float previous = a.y;
            for (int i = 1, n = Mathf.Max(1, Mathf.CeilToInt(distance / .25f)); i <= n; i++)
            {
                var p = Vector3.Lerp(a, b, (float)i / n); p.y = previous;
                if (!Floor(p, mask, out var floor) || Mathf.Abs(floor.y - previous) > .29f) return false;
                previous = floor.y;
            }
            return true;
        }
        public static List<Vector3> FindPath(Vector3 from, Vector3 target, int mask)
        {
            int size = Width * Width, start = Centre * Width + Centre;
            var nodes = new Vector3[size]; var costs = new float[size]; var parents = new int[size];
            var valid = new bool[size]; var closed = new bool[size];
            for (int i = 0; i < size; i++) { costs[i] = float.PositiveInfinity; parents[i] = -1; }
            nodes[start] = from; valid[start] = true; costs[start] = 0;
            Vector3 goal = Vector3.MoveTowards(from, target, (Centre - 2) * Cell);
            int best = start; float bestDistance = (from - goal).sqrMagnitude;
            for (int iteration = 0; iteration < 320; iteration++)
            {
                int current = -1; float score = float.PositiveInfinity;
                for (int i = 0; i < size; i++)
                {
                    if (!valid[i] || closed[i]) continue;
                    float value = costs[i] + Vector3.Distance(nodes[i], goal);
                    if (value < score) { score = value; current = i; }
                }
                if (current < 0) break;
                closed[current] = true;
                float d = (nodes[current] - goal).sqrMagnitude;
                if (d < bestDistance) { bestDistance = d; best = current; }
                if (d < Cell * Cell && Segment(nodes[current], goal, mask))
                {
                    var path = Trace(current); path.Add(goal); return path;
                }
                int x = current % Width, z = current / Width;
                for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++)
                {
                    if (dx == 0 && dz == 0 || x + dx < 0 || x + dx >= Width || z + dz < 0 || z + dz >= Width) continue;
                    int next = (z + dz) * Width + x + dx;
                    if (closed[next]) continue;
                    var p = new Vector3(from.x + (x + dx - Centre) * Cell, nodes[current].y, from.z + (z + dz - Centre) * Cell);
                    if (!Floor(p, mask, out p) || Mathf.Abs(p.y - nodes[current].y) > .29f
                        || Occupied(p, mask)
                        || !Segment(nodes[current], p, mask)) continue;
                    float cost = costs[current] + Vector3.Distance(nodes[current], p);
                    if (cost >= costs[next]) continue;
                    valid[next] = true; nodes[next] = p; costs[next] = cost; parents[next] = current;
                }
            }
            return best != start && bestDistance < (from - goal).sqrMagnitude * .5f ? Trace(best) : null;

            List<Vector3> Trace(int end)
            {
                var path = new List<Vector3>();
                for (int node = end; node != start && node >= 0; node = parents[node]) path.Add(nodes[node]);
                path.Reverse(); return path;
            }
        }
    }
}
