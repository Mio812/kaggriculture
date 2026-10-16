// kg_capi: plain-C interface over the bit-exact Kaggriculture engine (sim.hpp, kagsim 1.32.7 port, Apache-2.0).
// Purpose (0914 J0): run exact rollouts from inside a single-file Kaggle submission via ctypes — no pybind11, no Python ABI dependence.
//   Build: g++ -O2 -std=c++17 -fPIC -shared -static-libstdc++ -static-libgcc -I<dir with sim.hpp> kg_capi.cpp -o kg_capi.so
//   Tape record (int32, fixed REC = 1 + 3*MAXU + 1 + 3*MAXO per step): [n_units, (op,arg,n)*MAXU, n_orders, (op,item,n)*MAXO]
//   Flat state (double, len STATE_LEN): see LAYOUT below; mirrors kagsim.Game.observe()/set_state() field for field.
#include "sim.hpp"
#include <cstdint>
#include <cstring>
#include <vector>
using namespace kag;

static const int MAXU = 16;                 // units encoded per step (farmer + up to 15 hands)
static const int MAXO = 16;                 // orders per step (engine keeps 16, applies cfg.max_orders)
static const int REC = 1 + 3 * MAXU + 1 + 3 * MAXO;   // 98
static const int NT = 13;                   // fields per tile
static const int BS = 10;
static const int INVP = 16;                 // (item, qty) pairs per unit
// LAYOUT (doubles): 0 step, 1 day, 2 hour, 3 n_shops, 4..11 shops, 12..20 inventory[9], 21..29 prices[9],
//   farm p at FBASE + p*FLEN: money, hires_today, n_quadrants, n_units, pos_x[MAXU], pos_y[MAXU], tiles[BS*BS*NT],
//   has_private, shed[N_ITEMS], seeds[N_CROPS], inv[MAXU][INVP*2]
static const int FBASE = 30;
static const int FLEN = 4 + 2 * MAXU + BS * BS * NT + 1 + N_ITEMS + N_CROPS + MAXU * INVP * 2;
static const int STATE_LEN = FBASE + 2 * FLEN;

struct KG { Sim sim; std::vector<int32_t> exo; int exo_from = 0; int exo_n = 0; double exo_rev = 0, exo_spend = 0;
    KG(uint64_t seed, int steps) { Config c; c.seed = seed; c.episode_steps = steps; sim = Sim(c); }
    void apply_exo() {
        int t = sim.st.step; if (exo_n <= 0 || t < exo_from || t >= exo_from + exo_n) return;
        const int32_t* d = &exo[(size_t)(t - exo_from) * N_PRODUCTS];
        for (int it = 0; it < N_PRODUCTS; ++it) { int q = d[it]; if (q == 0) continue; int price = sim.st.market.prices[it];
            if (q > 0) { exo_rev += (double)q * price; if (price > 1) sim.st.market.inventory[it] += q; }
            else { exo_spend += (double)(-q) * price; sim.st.market.inventory[it] += q; } }
        // 价格在本步末 town_consume 里刷新(一步滞后, 与逐单位锁步报价的近似一致)
    } };

static void dec(const int32_t* r, Action& a) {
    a.clear();
    int nu = r[0]; if (nu < 1) nu = 1; if (nu > MAXU) nu = MAXU;
    a.n_units = nu;
    for (int u = 0; u < nu; ++u) { a.units[u].op = (uint8_t)r[1 + 3 * u]; a.units[u].arg = (uint8_t)r[2 + 3 * u]; a.units[u].n = (int16_t)r[3 + 3 * u]; }
    int no = r[1 + 3 * MAXU]; if (no < 0) no = 0; if (no > MAXO) no = MAXO;
    const int32_t* o = r + 2 + 3 * MAXU; a.n_orders = 0;
    for (int i = 0; i < no; ++i) { Order od; od.op = (uint8_t)o[3 * i]; od.item = (uint8_t)o[3 * i + 1]; od.n = o[3 * i + 2]; if (od.op != 0) a.orders[a.n_orders++] = od; }
}

extern "C" {
int kg_const(int k) {
    switch (k) { case 0: return REC; case 1: return MAXU; case 2: return MAXO; case 3: return STATE_LEN; case 4: return FLEN; case 5: return OP_INVALID; case 6: return N_ITEMS; case 7: return N_CROPS; case 8: return NT; case 9: return INVP; case 10: return FBASE; }
    return -1;
}
void* kg_new(uint64_t seed, int steps) { return new KG(seed, steps); }
void kg_free(void* g) { delete (KG*)g; }
int kg_step_count(void* g) { return ((KG*)g)->sim.st.step; }
int kg_done(void* g) { return ((KG*)g)->sim.st.done ? 1 : 0; }
double kg_money(void* g, int p) { return ((KG*)g)->sim.st.farms[p].money; }
void kg_step(void* g, const int32_t* ra, const int32_t* rb) { Action a, b; dec(ra, a); dec(rb, b); ((KG*)g)->apply_exo(); ((KG*)g)->sim.step(a, b); }
// rollout n_steps records (or until done); returns number of steps applied
int kg_rollout(void* g, const int32_t* A, const int32_t* B, int n_steps, double* out2) {
    KG* k = (KG*)g; Action a, b; int i = 0;
    for (; i < n_steps && !k->sim.st.done; ++i) { dec(A + (size_t)i * REC, a); dec(B + (size_t)i * REC, b); k->apply_exo(); k->sim.step(a, b); }
    out2[0] = k->sim.st.farms[0].money; out2[1] = k->sim.st.farms[1].money; return i;
}
void kg_set_exo(void* g, const int32_t* deltas, int from_step, int n_steps) { KG* k = (KG*)g; k->exo.assign(deltas, deltas + (size_t)n_steps * N_PRODUCTS); k->exo_from = from_step; k->exo_n = n_steps; k->exo_rev = 0; k->exo_spend = 0; }
void kg_clear_exo(void* g) { KG* k = (KG*)g; k->exo.clear(); k->exo_n = 0; }
void kg_exo_stats(void* g, double* out) { KG* k = (KG*)g; out[0] = k->exo_rev; out[1] = k->exo_spend; }
void kg_set_shop_schedule(const int32_t* ids, int n) { g_shop_schedule.clear(); for (int i = 0; i < n; ++i) g_shop_schedule.push_back((uint8_t)ids[i]); }
void kg_set_fixed_shops(int on) { g_fixed_shops = on != 0; }

static void put_tile(const Tile& t, double* d) {
    d[0] = (double)t.kind; d[1] = t.what; d[2] = t.planted_day; d[3] = t.watered_today ? 1 : 0; d[4] = t.consecutive_dry; d[5] = t.yield_units; d[6] = t.max_lifespan_step; d[7] = t.fertilized_until_day;
    d[8] = t.has_animal ? 1 : 0; d[9] = t.fed_today ? 1 : 0; d[10] = t.cared_today ? 1 : 0; d[11] = t.fertilizer_available ? 1 : 0; d[12] = t.pending_care_bonus;
}
static void get_tile(Tile& t, const double* d) {
    t = Tile{}; t.kind = (TileKind)(int)d[0]; t.what = (uint8_t)(int)d[1]; t.planted_day = (int16_t)(int)d[2]; t.watered_today = d[3] != 0; t.consecutive_dry = (int8_t)(int)d[4]; t.yield_units = (int8_t)(int)d[5];
    t.max_lifespan_step = (int32_t)d[6]; t.fertilized_until_day = (int16_t)(int)d[7]; t.has_animal = d[8] != 0; t.fed_today = d[9] != 0; t.cared_today = d[10] != 0; t.fertilizer_available = d[11] != 0; t.pending_care_bonus = (int8_t)(int)d[12];
}
// full engine state → flat (both farms' privates included: for rollout-internal states / roundtrip tests)
void kg_observe(void* g, double* S) {
    const State& st = ((KG*)g)->sim.st;
    S[0] = st.step; S[1] = st.day; S[2] = st.hour; S[3] = st.n_shops;
    for (int i = 0; i < 8; ++i) S[4 + i] = i < st.n_shops ? st.shops[i] : -1;
    for (int i = 0; i < N_PRODUCTS; ++i) { S[12 + i] = st.market.inventory[i]; S[21 + i] = st.market.prices[i]; }
    for (int p = 0; p < 2; ++p) {
        const Farm& f = st.farms[p]; double* d = S + FBASE + p * FLEN;
        d[0] = f.money; d[1] = f.hires_today; d[2] = f.n_quadrants; d[3] = f.n_units;
        for (int u = 0; u < MAXU; ++u) { d[4 + u] = u < f.n_units ? f.pos_x[u] : 0; d[4 + MAXU + u] = u < f.n_units ? f.pos_y[u] : 0; }
        double* tl = d + 4 + 2 * MAXU;
        for (int y = 0; y < BS; ++y) for (int x = 0; x < BS; ++x) put_tile(f.tiles[y][x], tl + (y * BS + x) * NT);
        double* pv = tl + BS * BS * NT; pv[0] = 1;
        for (int i = 0; i < N_ITEMS; ++i) pv[1 + i] = f.shed[i];
        for (int i = 0; i < N_CROPS; ++i) pv[1 + N_ITEMS + i] = f.seeds[i];
        double* iv = pv + 1 + N_ITEMS + N_CROPS;
        for (int u = 0; u < MAXU; ++u) for (int k = 0; k < INVP; ++k) {
            if (u < f.n_units && k < f.inv_nkeys[u]) { int it = f.inv_keys[u][k]; iv[(u * INVP + k) * 2] = it; iv[(u * INVP + k) * 2 + 1] = f.inv[u][it]; }
            else { iv[(u * INVP + k) * 2] = -1; iv[(u * INVP + k) * 2 + 1] = 0; }
        }
    }
}
// flat → engine state (mirror of kagsim set_state: farms fully, privates only where has_private == 1)
void kg_set_state(void* g, const double* S, uint64_t seed_hint) {
    KG* k = (KG*)g; k->sim.cfg.seed = seed_hint; State& st = k->sim.st;
    st.step = (int)S[0]; st.day = (int)S[1]; st.hour = (int)S[2]; st.done = false;
    st.n_shops = 0; int ns = (int)S[3];
    for (int i = 0; i < ns && i < MAX_SHOP_INSTANCES; ++i) { int id = (int)S[4 + i]; if (id >= 0 && id < 8) st.shops[st.n_shops++] = (uint8_t)id; }
    for (int i = 0; i < N_PRODUCTS; ++i) { st.market.inventory[i] = (int32_t)S[12 + i]; st.market.prices[i] = (int32_t)S[21 + i]; }
    for (int p = 0; p < 2; ++p) {
        Farm& f = st.farms[p]; const double* d = S + FBASE + p * FLEN;
        f.money = d[0]; f.hires_today = (int)d[1]; f.n_quadrants = (int)d[2]; int nu = (int)d[3]; if (nu < 1) nu = 1; if (nu > MAXU) nu = MAXU; f.n_units = nu;
        for (int u = 0; u < nu; ++u) { f.pos_x[u] = (int8_t)(int)d[4 + u]; f.pos_y[u] = (int8_t)(int)d[4 + MAXU + u]; }
        const double* tl = d + 4 + 2 * MAXU;
        for (int y = 0; y < BS; ++y) for (int x = 0; x < BS; ++x) get_tile(f.tiles[y][x], tl + (y * BS + x) * NT);
        for (int u = 0; u < MAX_UNITS; ++u) f.inv_clear(u);
        for (int i = 0; i < N_ITEMS; ++i) f.shed[i] = 0;
        f.shed_total = 0;
        for (int i = 0; i < N_CROPS; ++i) f.seeds[i] = 0;
        const double* pv = tl + BS * BS * NT;
        if (pv[0] != 0) {
            for (int i = 0; i < N_ITEMS; ++i) { f.shed[i] = (int16_t)(int)pv[1 + i]; f.shed_total += f.shed[i]; }
            for (int i = 0; i < N_CROPS; ++i) f.seeds[i] = (int16_t)(int)pv[1 + N_ITEMS + i];
            const double* iv = pv + 1 + N_ITEMS + N_CROPS;
            for (int u = 0; u < nu; ++u) for (int kk = 0; kk < INVP; ++kk) { int it = (int)iv[(u * INVP + kk) * 2]; int q = (int)iv[(u * INVP + kk) * 2 + 1]; if (it >= 0 && it < N_ITEMS && q > 0) f.inv_add(u, it, q); }
        }
    }
}
// telemetry: out[0..8] produced, [9..17] sold, [18..26] discarded, [27] refused_product, [28] refused_seed, [29] refused_animal, [30] refused_hire, [31] refused_land, [32] hire_paid, [33] sell_revenue, [34] total_spend, [35] sell_dead
void kg_telemetry(void* g, int p, double* out) {
    const Farm& f = ((KG*)g)->sim.st.farms[p];
    for (int i = 0; i < 9; ++i) { out[i] = f.produced[i]; out[9 + i] = f.sold_units[i]; out[18 + i] = f.discarded[i]; }
    out[27] = f.tel_refused_product; out[28] = f.tel_refused_seed; out[29] = f.tel_refused_animal; out[30] = f.tel_refused_hire; out[31] = f.tel_refused_land; out[32] = f.tel_hire_paid; out[33] = f.sell_revenue; out[34] = f.total_spend; out[35] = f.tel_sell_dead;
}
}
