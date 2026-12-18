#!/usr/bin/env python3
"""Compact sound, complete, terminating ALC TBox+ABox verifier (SLP.11, SLP.16-SLP.20)."""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure

TOP, BOT = ("T",), ("F",)


def ok_id(x, w=True):
    return isinstance(x, str) and bool(x) and not (w and x.startswith("_w_"))


def ok_c(c):
    if isinstance(c, str):
        return ok_id(c)
    if not isinstance(c, list) or len(c) < 2:
        return False
    op = c[0]
    return (
        (op == "Not" and len(c) == 2 and ok_c(c[1]))
        or (op in ("And", "Or") and len(c) >= 3 and all(ok_c(x) for x in c[1:]))
        or (op in ("Some", "All") and len(c) == 3 and ok_id(c[1], False) and ok_c(c[2]))
    )


def ok_ax(a):
    if not isinstance(a, list) or len(a) < 3:
        return False
    op = a[0]
    return (
        (op in ("SubClassOf", "EquivalentClasses") and len(a) == 3 and ok_c(a[1]) and ok_c(a[2]))
        or (op == "ClassAssertion" and len(a) == 3 and ok_c(a[1]) and ok_id(a[2]))
        or (op == "RoleAssertion" and len(a) == 4 and ok_id(a[1], False) and ok_id(a[2]) and ok_id(a[3]))
        or (op == "DisjointClasses" and all(ok_c(x) for x in a[1:]))
        or (op == "DifferentIndividuals" and all(ok_id(x) for x in a[1:]))
    )


def neg_lit(k):
    return ("N" if k[0] == "P" else "P", k[1]) if k[0] in ("P", "N") else None


def mk(op, items):
    res, seen = [], set()
    bad, skip = (BOT, TOP) if op == "And" else (TOP, BOT)
    for it in items:
        for x in (it[1] if it[0] == op else (it,)):
            if x == bad or neg_lit(x) in seen:
                return bad
            if x != skip and x not in seen:
                seen.add(x)
                res.append(x)
    return skip if not res else res[0] if len(res) == 1 else (op, tuple(res))


def nnf(c, neg=False):
    if c in ("Top", "Bot"):
        return BOT if (c == "Top") == neg else TOP
    if isinstance(c, str):
        return ("N" if neg else "P", c)
    op = c[0]
    if op == "Not":
        return nnf(c[1], not neg)
    if op in ("And", "Or"):
        return mk(op if not neg else ("Or" if op == "And" else "And"), (nnf(x, neg) for x in c[1:]))
    sop = op if not neg else ("All" if op == "Some" else "Some")
    sub = nnf(c[2], neg)
    return BOT if sop == "Some" and sub == BOT else TOP if sop == "All" and sub == TOP else (sop, c[1], sub)


def atoms(c, out):
    if isinstance(c, str):
        if c not in ("Top", "Bot"):
            out.add(c)
    else:
        for x in c[1 if c[0] in ("Not", "And", "Or") else 2:]:
            atoms(x, out)


def solve_comp(L_list, adj, gcis, trigs, ancestors=(), lvl=0, sat_cache=None):
    init_key = frozenset(L_list[0]) if sat_cache is not None and not adj and len(L_list) == 1 else None
    if init_key is not None and init_key in sat_cache:
        return True, 0, False
    for Lu in L_list:
        Lu.update((g, 0) for g in gcis)
    cur_L, stack = L_list, []
    while True:
        changed, ok = True, True
        while changed:
            changed, branch = False, None
            for u, Lu in enumerate(cur_L):
                if BOT in Lu:
                    ok, conf, changed = False, Lu[BOT], False
                    break
                for k, d in list(Lu.items()):
                    nk = neg_lit(k)
                    if nk in Lu:
                        ok, conf, changed = False, d | Lu[nk], False
                        break
                    tag = k[0]
                    if tag == "P":
                        for ops, rhs in trigs.get(k[1], ()):
                            if rhs not in Lu and all(p in Lu for p in ops):
                                m = d
                                for p in ops:
                                    m |= Lu[p]
                                Lu[rhs], changed = m, True
                    elif tag == "And":
                        for c in k[1]:
                            if c not in Lu:
                                Lu[c], changed = d, True
                    elif tag == "All":
                        for v in adj.get((u, k[1]), ()):
                            if k[2] not in cur_L[v]:
                                cur_L[v][k[2]], changed = d, True
                    elif tag == "Or" and not any(c in Lu for c in k[1]):
                        open_c, fmask = [], d
                        for c in k[1]:
                            nc = neg_lit(c)
                            if nc in Lu:
                                fmask |= Lu[nc]
                            elif c != BOT:
                                open_c.append(c)
                        if not open_c:
                            ok, conf, changed = False, fmask, False
                            break
                        if len(open_c) == 1:
                            Lu[open_c[0]], changed = fmask, True
                        elif branch is None:
                            branch = (u, d, open_c, fmask)
                if not ok:
                    break
        if ok:
            if ancestors and any(frozenset(cur_L[0]) <= anc for anc in ancestors):
                return True, 0, True
            if sat_cache is not None and not adj and len(cur_L) == 1 and frozenset(cur_L[0]) in sat_cache:
                if init_key is not None:
                    sat_cache.add(init_key)
                return True, 0, False
            if branch is not None:
                u, d, open_c, fmask = branch
                open_c.sort(key=lambda x: 0 if x[0] == "N" else 1 if x[0] == "All" else 2)
                bit = 1 << lvl
                lvl += 1
                stack.append([cur_L, u, d, open_c, 1, bit, fmask])
                cur_L = [m.copy() for m in cur_L]
                cur_L[u][open_c[0]] = d | bit
                continue
            used_blk = False
            for u, Lu in enumerate(cur_L):
                for k, ds in Lu.items():
                    if k[0] == "Some":
                        r, C = k[1], k[2]
                        if not ancestors and any(C in cur_L[v] for v in adj.get((u, r), ())):
                            continue
                        child = {ak[2]: ad for ak, ad in Lu.items() if ak[0] == "All" and ak[1] == r}
                        child[C] = ds
                        ok, child_conf, c_blk = solve_comp([child], {}, gcis, trigs, ancestors + (frozenset(Lu),), lvl, sat_cache)
                        used_blk |= c_blk
                        if not ok:
                            conf = child_conf | ds
                            break
                if not ok:
                    break
            if ok:
                if sat_cache is not None and not adj and len(cur_L) == 1 and not used_blk:
                    sat_cache.add(frozenset(cur_L[0]))
                    if init_key is not None:
                        sat_cache.add(init_key)
                return True, 0, used_blk
        while stack:
            fr = stack[-1]
            bit = fr[5]
            if not (conf & bit):
                stack.pop()
                lvl -= 1
                continue
            fr[6] |= conf
            if fr[4] < len(fr[3]):
                c = fr[3][fr[4]]
                fr[4] += 1
                cur_L = [m.copy() for m in fr[0]]
                cur_L[fr[1]][c] = fr[2] | bit
                break
            stack.pop()
            lvl -= 1
            conf = fr[6] & ~bit
        else:
            return False, conf, False


def kb_sat(base_ax, extra_ax=(), only=None):
    at = set()
    for ax in base_ax:
        if ax[0] in ("SubClassOf", "EquivalentClasses", "DisjointClasses", "ClassAssertion"):
            for c in (ax[1:2] if ax[0] == "ClassAssertion" else ax[1:]):
                atoms(c, at)
    nodes = {"_w_Top": {TOP: 0}, **{"_w_" + a: {("P", a): 0} for a in at}}
    gcis, trigs, seen_r, adj_raw, undir = [], {}, set(), {}, {}

    def add_sub(nc, d):
        if nc == TOP or d == TOP:
            return True
        if d[0] == "And":
            return all(add_sub(nc, x) for x in d[1])
        if nc[0] == "And":
            return all(add_sub(x, d) for x in nc[1])
        g = mk("Or", (nc, d))
        if g == TOP:
            return True
        if g == BOT:
            return False
        if g[0] == "N":
            neg, rhs = (g[1],), BOT
        elif g[0] == "Or":
            neg = tuple(sorted(x[1] for x in g[1] if x[0] == "N"))
            pos = [x for x in g[1] if x[0] != "N"]
            rhs = BOT if not pos else pos[0] if len(pos) == 1 else ("Or", tuple(pos))
        else:
            neg, rhs = (), g
        if neg:
            ps = tuple(("P", a) for a in neg)
            if (ps, rhs) not in seen_r:
                seen_r.add((ps, rhs))
                for a in neg:
                    trigs.setdefault(a, []).append((tuple(p for p in ps if p[1] != a), rhs))
        else:
            gcis.append(g)
        return True

    for ax in (*base_ax, *extra_ax):
        op = ax[0]
        if op in ("SubClassOf", "EquivalentClasses"):
            if not add_sub(nnf(ax[1], True), nnf(ax[2])) or (op == "EquivalentClasses" and not add_sub(nnf(ax[2], True), nnf(ax[1]))):
                return False
        elif op == "DisjointClasses":
            cs = ax[1:]
            if any(not add_sub(nnf(cs[i], True), nnf(cs[j], True)) for i in range(len(cs)) for j in range(i + 1, len(cs))):
                return False
        elif op == "ClassAssertion":
            nodes.setdefault(ax[2], {})[nnf(ax[1])] = 0
        elif op == "RoleAssertion":
            _, r, a, b = ax
            nodes.setdefault(a, {}); nodes.setdefault(b, {})
            adj_raw.setdefault((a, r), []).append(b)
            undir.setdefault(a, set()).add(b)
            undir.setdefault(b, set()).add(a)
        elif len(set(ax[1:])) < len(ax[1:]):
            return False
    gcis = tuple(dict.fromkeys(gcis))
    seen, sat_cache = set(), set()
    starts = [only] if only is not None and only in nodes else list(nodes)
    for start in starts:
        if start not in seen:
            comp, q = [], [start]
            seen.add(start)
            while q:
                cur = q.pop()
                comp.append(cur)
                nbs = undir.get(cur, set()) - seen
                seen |= nbs
                q.extend(nbs)
            idx = {x: i for i, x in enumerate(comp)}
            adj = {(idx[a], r): [idx[b] for b in bs] for (a, r), bs in adj_raw.items() if a in idx}
            if not solve_comp([nodes[x] for x in comp], adj, gcis, trigs, sat_cache=sat_cache)[0]:
                return False
    return True


def subst(ax, s, d):
    k = 2 if ax[0] in ("ClassAssertion", "RoleAssertion") else 1 if ax[0] == "DifferentIndividuals" else None
    return ax if k is None else ax[:k] + [d if x == s else x for x in ax[k:]]


def entails(rest, ax, assume_sat=False):
    op = ax[0]
    if op == "SubClassOf":
        ent = "_ent_x"
        while any(ent in a for a in rest):
            ent += "_"
        return not kb_sat(rest, [["ClassAssertion", ["And", ax[1], ["Not", ax[2]]], ent]], only=ent if assume_sat else None)
    if op == "EquivalentClasses":
        return entails(rest, ["SubClassOf", ax[1], ax[2]], assume_sat) and entails(rest, ["SubClassOf", ax[2], ax[1]], assume_sat)
    if op == "DisjointClasses":
        cs = ax[1:]
        return all(entails(rest, ["SubClassOf", ["And", cs[i], cs[j]], "Bot"], assume_sat) for i in range(len(cs)) for j in range(i + 1, len(cs)))
    if op == "ClassAssertion":
        return not kb_sat(rest, [["ClassAssertion", ["Not", ax[1]], ax[2]]], only=ax[2] if assume_sat else None)
    if op == "RoleAssertion":
        return ax in rest
    inds = ax[1:]
    return all(not kb_sat([subst(a, inds[j], inds[i]) for a in rest], only=inds[i] if assume_sat else None) for i in range(len(inds)) for j in range(i + 1, len(inds)))


def all_mus(el_axs):
    n = len(el_axs)
    full = (1 << n) - 1
    memo, mus, sat_hs, pend = {0: True}, [], [], [0]

    def sat(mask):
        if mask in memo:
            return memo[mask]
        if any((mask & m) == m for m in mus):
            return False
        if any((mask & (full ^ h)) == mask for h in sat_hs):
            return True
        memo[mask] = kb_sat([ax for i in range(n) if (mask >> i) & 1 for ax in el_axs[i]])
        return memo[mask]

    def add_mus(m):
        nonlocal sat_hs, pend
        mus.append(m)
        both = sat_hs + pend
        keep = [h for h in both if h & m]
        sat_hs = [h for h in sat_hs if h & m]
        pend = [h for h in pend if h & m] + [
            h | (1 << i) for h in both if not (h & m) for i in range(n)
            if (m >> i) & 1 and not any(((h | (1 << i)) & k) == k for k in keep)
        ]

    if sat(full):
        return []
    for i in range(n):
        if not sat(1 << i):
            add_mus(1 << i)
    while pend:
        h = pend[-1]
        if sat(full ^ h):
            sat_hs.append(pend.pop())
        else:
            c = full ^ h
            for i in range(n):
                b = 1 << i
                if c & b and not sat(c ^ b):
                    c ^= b
            add_mus(c)
    return mus


def verify(glossary, doc, formal_path):
    V = [{"figure": f, "elements": [w], "detail": d} for f, w, d in measure.measure([glossary, doc])]
    els = [e for p in (glossary, doc) for e in measure.parse(Path(p), [])]
    defs, owners = {}, {}
    for e in els:
        if e["kind"] == "definition" and "defines" in e["meta"]:
            t = e["meta"]["defines"]
            defs.setdefault(t, e["text"])
            for v in e["meta"].get("variants", "").split(","):
                if v.strip():
                    owners.setdefault(v.strip().lower(), set()).add(t)
    term_of = {v: sorted(ts)[0] for v, ts in owners.items()}
    formal = json.loads(Path(formal_path).read_text(encoding="utf-8"))
    ok_f = isinstance(formal, dict) and isinstance(formal.get("elements"), dict)
    fels = formal["elements"] if ok_f else {}
    if not ok_f or formal.get("logic") not in (None, "ALC"):
        V.append({"figure": "form", "elements": ["formal.json"], "detail": "malformed formalisation"})
    bad = set()
    for eid, entry in sorted(fels.items()):
        if not isinstance(entry, dict) or ("axioms" in entry and (not isinstance(entry["axioms"], list) or any(not ok_ax(a) for a in entry["axioms"]))):
            bad.add(eid)
            V.append({"figure": "form", "elements": [eid], "detail": "malformed formalisation"})
    sigma = {}
    for e in els:
        if e["kind"] in ("definition", "rule", "claim"):
            eid = e["id"]
            uses = {term_of[u.strip().lower()] for u in measure.MARK.findall(e["text"]) if u.strip().lower() in term_of}
            payload = {"id": eid, "kind": e["kind"], "text": e["text"], "defs": {t: defs[t] for t in sorted(uses) if t in defs}}
            sh = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
            entry = fels.get(eid)
            axs = entry.get("axioms") if isinstance(entry, dict) else None
            if eid not in fels or (isinstance(entry, dict) and entry.get("source_hash") != sh) or (eid not in bad and not axs):
                V.append({"figure": "completeness", "elements": [eid], "detail": "missing or stale formalisation"})
            if eid not in bad and isinstance(axs, list) and axs:
                sigma.setdefault(eid, axs)
    s_ids = sorted(sigma)
    mus = all_mus([sigma[eid] for eid in s_ids])
    bad_mask = 0
    for m in mus:
        bad_mask |= m
        V.append({"figure": "fit", "elements": [s_ids[i] for i in range(len(s_ids)) if (m >> i) & 1], "detail": "minimal unsatisfiable subset"})
    prime = [i for i in range(len(s_ids)) if not ((bad_mask >> i) & 1)]
    redundant = sorted(s_ids[i] for i in prime if all(entails([ax for j in prime if j != i for ax in sigma[s_ids[j]]], ax, assume_sat=True) for ax in sigma[s_ids[i]]))
    V.sort(key=lambda v: (measure.FIGURES.index(v["figure"]), v["elements"], v["detail"]))
    totals = {f: sum(1 for v in V if v["figure"] == f) for f in measure.FIGURES}
    totals["economy"] = len(redundant)
    totals["slop"] = slop = sum(totals[f] for f in measure.FIGURES)
    return {"violations": V, "economy": len(redundant), "redundant": redundant, "totals": totals, "slop": slop}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pos = [a for a in argv if a != "--json"]
    if len(pos) != 3:
        sys.stderr.write("Usage: logic_verifier.py <glossary.md> <doc.md> <formal.json> [--json]\n")
        return 2
    res = verify(*pos)
    if "--json" in argv:
        print(json.dumps(res, sort_keys=True, ensure_ascii=False))
    else:
        for v in res["violations"]:
            print(f"{v['figure']}\t{','.join(v['elements'])}\t{v['detail']}")
        for r in res["redundant"]:
            print(f"economy\t{r}\tredundant")
        t = res["totals"]
        print("totals\t" + "  ".join(f"{f}={t[f]}" for f in measure.FIGURES) + f"  slop={res['slop']}")
    return 1 if res["slop"] else 0


if __name__ == "__main__":
    sys.exit(main())
