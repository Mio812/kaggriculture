// kagsim: Python bindings for the bit-exact Kaggriculture C++ engine.
//
// L0 batch API: pre-convert action streams once, then play
// fixed-vs-fixed episodes at C++ speed (~1,000+ eps/sec/core):
//
//     import kagsim
//     s = kagsim.Stream(actions)              # list of {farmer,hands,market}
//     bank_a, bank_b = kagsim.run_episode(s, s2, seed)
//     results = kagsim.run_many([(s, s2, seed), ...])   # GIL released
//
// Engine core: sim.hpp, based on nikital7's bit-exact 1.32.6 port,
// patched to 1.32.7 (hinge scarcity branch) and re-validated trace-exact.
// Action encoding mirrors tools/export_trace.py exactly.

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <atomic>
#include <thread>
#include <algorithm>
#include <string>
#include <unordered_map>
#include <vector>

#include "../sim/sim.hpp"

namespace py = pybind11;
using namespace kag;

static const std::unordered_map<std::string, uint8_t> OPI = {
    {"PASS", 0}, {"NORTH", 1}, {"SOUTH", 2}, {"EAST", 3}, {"WEST", 4},
    {"PICKUP", 5}, {"DROP", 6}, {"PLACE", 7}, {"PLANT", 8}, {"WATER", 9},
    {"HARVEST", 10}, {"FERTILIZE", 11}, {"DIG", 12}, {"BUILD_COOP", 13},
    {"BUILD_PASTURE", 14}, {"FEED", 15}, {"COLLECT_FERTILIZER", 16},
    {"CARE", 17}};
static const std::unordered_map<std::string, uint8_t> ITI = {
    {"WHEAT", 0}, {"CARROT", 1}, {"TOMATO", 2}, {"STRAWBERRY", 3},
    {"MELON", 4}, {"EGG", 5}, {"MILK", 6}, {"WOOL", 7}, {"FERTILIZER", 8},
    {"GOOSE", 9}, {"COW", 10}, {"SHEEP", 11}};
static const std::unordered_map<std::string, uint8_t> MOPI = {
    {"HIRE", 1}, {"BUY_LAND", 2}, {"BUY_SEED", 3}, {"BUY_PRODUCT", 4},
    {"BUY_ANIMAL", 5}, {"SELL", 6}};

// 0903: 真引擎接受字符串数量(如 ['PICKUP','WHEAT','4']); kagsim 原来 cast<long> 失败回落 1/0 ⇒ 3/19 天梯回放不能逐位重放
static long to_long_arg(const py::handle& x) {
    try { return x.cast<long>(); } catch (...) {}
    try { std::string t = py::str(x).cast<std::string>(); size_t a = t.find_first_not_of(" 	"); if (a == std::string::npos) throw 0; return static_cast<long>(std::stod(t.substr(a))); } catch (...) {}
    throw std::runtime_error("bad numeric arg");
}
static UnitAction conv_unit(const py::handle& h) {
    UnitAction u;                       // defaults to PASS
    if (!py::isinstance<py::list>(h)) return u;
    auto v = h.cast<py::list>();
    if (v.size() == 0) return u;
    auto it = OPI.find(py::str(v[0]).cast<std::string>());
    u.op = (it == OPI.end()) ? OP_INVALID : it->second;
    if (v.size() >= 2 && py::isinstance<py::str>(v[1])) {
        auto ii = ITI.find(v[1].cast<std::string>());
        u.arg = (ii == ITI.end()) ? 255 : ii->second;
    }
    if (v.size() >= 3) {
        try { u.n = static_cast<int16_t>(to_long_arg(v[2])); }
        catch (...) { u.n = 1; }
    }
    return u;
}

static Order conv_order(const py::handle& h) {
    Order o;                            // defaults to M_NONE
    if (!py::isinstance<py::list>(h)) return o;
    auto v = h.cast<py::list>();
    if (v.size() == 0) return o;
    auto it = MOPI.find(py::str(v[0]).cast<std::string>());
    if (it == MOPI.end()) return o;
    if (it->second == 1 || it->second == 2) {    // HIRE / BUY_LAND
        o.op = it->second; o.item = 0; o.n = 1;
        return o;
    }
    if (v.size() < 3) return o;
    o.op = it->second;
    auto ii = ITI.find(py::str(v[1]).cast<std::string>());
    o.item = (ii == ITI.end()) ? 255 : ii->second;
    try { o.n = static_cast<int32_t>(to_long_arg(v[2])); }
    catch (...) { o.n = 0; if (o.n == 0) o.op = 0; }
    return o;
}

static Action conv_action(const py::handle& t) {
    Action a;
    a.clear();
    if (py::isinstance<py::dict>(t)) {
        auto d = t.cast<py::dict>();
        if (d.contains("farmer"))
            a.units[0] = conv_unit(d["farmer"]);
        int nu = 1;
        if (d.contains("hands")) {
            for (const auto& hh : d["hands"].cast<py::list>()) {
                if (nu >= MAX_UNITS) break;
                a.units[nu++] = conv_unit(hh);
            }
        }
        a.n_units = nu;
        if (d.contains("market")) {
            for (const auto& oo : d["market"].cast<py::list>()) {
                if (a.n_orders >= 16) break;
                Order o = conv_order(oo);
                if (o.op != 0) a.orders[a.n_orders++] = o;
            }
        }
    }
    return a;
}

struct Stream {
    std::vector<Action> turns;
    explicit Stream(const py::list& acts) {
        turns.reserve(acts.size());
        for (const auto& t : acts)
            turns.push_back(conv_action(t));
    }
    size_t size() const { return turns.size(); }
};

// ---------------------------------------------------------------- L1
// Step-mode: the simulator exposed turn by turn, emitting the SAME
// observation dicts the real interpreter hands each seat, so a Python
// agent (an adaptive rival, a decision layer, an RL loop) behaves
// identically inside the simulator. Validated two ways in
// tests/test_l1.py: a lockstep observation diff against the real
// environment, and a real adaptive agent reproducing its real-env
// banks to the dollar.

static const char* ITEM_NAMES[12] = {
    "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK",
    "WOOL", "FERTILIZER", "GOOSE", "COW", "SHEEP"};
static const char* SHOP_NAMES[8] = {
    "BAKERY", "BRUNCH_SPOT", "FARMERS_MARKET", "ICE_CREAM_SHOP",
    "PET_CAFE", "PIZZA_SHOP", "SMOOTHIE_SHOP", "YARN_STORE"};
static const char* QUAD_NAMES[4] = {"NW", "NE", "SW", "SE"};

static py::object ser_tile(const Tile& t) {
    switch (t.kind) {
    case T_EMPTY:
        return py::none();
    case T_LOCKED:
        return py::str("LOCKED");
    case T_WEED: {
        py::dict d;
        d["kind"] = "WEED";
        return d;
    }
    case T_PLANT: {
        py::dict d;
        d["kind"] = "PLANT";
        d["crop"] = ITEM_NAMES[t.what];
        d["planted_day"] = static_cast<int>(t.planted_day);
        d["watered_today"] = t.watered_today;
        d["consecutive_unwatered"] = static_cast<int>(t.consecutive_dry);
        d["yield_units"] = static_cast<int>(t.yield_units);
        d["max_lifespan_step"] = static_cast<int>(t.max_lifespan_step);
        d["fertilized_until_day"] = static_cast<int>(t.fertilized_until_day);
        return d;
    }
    case T_COOP:
    case T_PASTURE: {
        py::dict d;
        d["kind"] = (t.kind == T_COOP) ? "COOP" : "PASTURE";
        if (t.has_animal) {
            d["animal"] = ITEM_NAMES[t.what];
            d["placed_day"] = static_cast<int>(t.planted_day);
            d["yield_units"] = static_cast<int>(t.yield_units);
            d["consecutive_unfed"] = static_cast<int>(t.consecutive_dry);
            d["fed_today"] = t.fed_today;
            d["cared_today"] = t.cared_today;
            d["fertilizer_available"] = t.fertilizer_available;
            d["pending_care_bonus"] = static_cast<int>(t.pending_care_bonus);
        }
        return d;
    }
    }
    return py::none();
}

static py::dict ser_farm(const Farm& f, int bs) {
    py::dict d;
    d["money"] = f.money;
    py::list tiles;
    for (int y = 0; y < bs; ++y) {
        py::list row;
        for (int x = 0; x < bs; ++x)
            row.append(ser_tile(f.tiles[y][x]));
        tiles.append(row);
    }
    d["tiles"] = tiles;
    py::list farmer;
    farmer.append(static_cast<int>(f.pos_x[0]));
    farmer.append(static_cast<int>(f.pos_y[0]));
    d["farmer"] = farmer;
    py::list hands;
    for (int u = 1; u < f.n_units; ++u) {
        py::list p;
        p.append(static_cast<int>(f.pos_x[u]));
        p.append(static_cast<int>(f.pos_y[u]));
        hands.append(p);
    }
    d["hands"] = hands;
    py::list quads;
    for (int q = 0; q < f.n_quadrants; ++q)
        quads.append(QUAD_NAMES[q]);
    d["unlocked_quadrants"] = quads;
    d["hires_today"] = f.hires_today;
    return d;
}

struct Game {
    Sim sim;
    py::dict telemetry(int player) const {
        const Farm& f = sim.st.farms[player];
        py::dict t;
        t["sell_dead_units"] = f.tel_sell_dead;
        t["refused_buy_product"] = f.tel_refused_product;
        t["refused_buy_seed"] = f.tel_refused_seed;
        t["refused_buy_animal"] = f.tel_refused_animal;
        t["refused_hire"] = f.tel_refused_hire;
        t["refused_buy_land"] = f.tel_refused_land;
        t["hire_paid"] = f.tel_hire_paid;
        t["sell_revenue"] = f.sell_revenue;
        t["total_spend"] = f.total_spend;
        int32_t disc = 0, sold = 0;
        for (int i = 0; i < N_ITEMS; ++i) { disc += f.discarded[i]; sold += f.sold_units[i]; }
        t["shed_discarded_units"] = disc;
        t["sold_units"] = sold;
        static const char* NM[] = {"WHEAT","CARROT","TOMATO","STRAWBERRY","MELON","EGG","MILK","WOOL","FERTILIZER"};
        py::dict ps, pp, pd;
        for (int i = 0; i < N_ITEMS && i < 9; ++i) { ps[NM[i]] = f.sold_units[i]; pp[NM[i]] = f.produced[i]; pd[NM[i]] = f.discarded[i]; }
        t["sold_by_item"] = ps; t["produced_by_item"] = pp; t["discarded_by_item"] = pd;
        static const char* OPN[] = {"PASS","NORTH","SOUTH","EAST","WEST","PICKUP","DROP","PLACE","PLANT","WATER","HARVEST","FERTILIZE","DIG","BUILD_COOP","BUILD_PASTURE","FEED","COLLECT_FERTILIZER","CARE","INVALID"};
        py::dict uo, un, sr;
        for (int i = 0; i <= OP_INVALID; ++i) { uo[OPN[i]] = f.tel_unit_ok[i]; un[OPN[i]] = f.tel_unit_noop[i]; }
        for (int i = 0; i < N_ITEMS && i < 9; ++i) sr[NM[i]] = f.sell_rev_item[i];
        t["unit_ok"] = uo; t["unit_noop"] = un; t["unit_missing"] = f.tel_unit_missing; t["sell_rev_by_item"] = sr;
        { py::dict cl, es, bl; const char* AN[] = {"GOOSE","COW","SHEEP"};
          for (int i = 0; i < 3; ++i) { cl[AN[i]] = f.tel_cap_lost[i]; es[AN[i]] = f.tel_escaped[i]; bl[AN[i]] = f.tel_bonus_lost[i]; }
          t["animal_cap_lost"] = cl; t["animal_escaped"] = es; t["animal_bonus_lost"] = bl; t["fert_lost"] = f.tel_fert_lost; }
        t["spend_seed"] = f.spend_seed; t["spend_animal"] = f.spend_animal; t["spend_product"] = f.spend_product; t["spend_land"] = f.spend_land;
        return t;
    }
    explicit Game(uint64_t seed, int steps = 720) {
        Config c;
        c.seed = seed;
        c.episode_steps = steps;
        sim = Sim(c);
    }
    py::dict observe(int player) const {
        const auto& st = sim.st;
        py::dict o;
        o["remainingOverageTime"] = 60;
        o["step"] = st.step;
        o["player"] = player;
        py::list farms;
        farms.append(ser_farm(st.farms[0], sim.cfg.board_size));
        farms.append(ser_farm(st.farms[1], sim.cfg.board_size));
        o["farms"] = farms;
        py::dict inv, prices;
        for (int i = 0; i < N_PRODUCTS; ++i) {
            inv[ITEM_NAMES[i]] = st.market.inventory[i];
            prices[ITEM_NAMES[i]] = st.market.prices[i];
        }
        py::dict market;
        market["inventory"] = inv;
        market["prices"] = prices;
        o["market"] = market;
        py::list shops;
        for (int i = 0; i < st.n_shops; ++i)
            shops.append(SHOP_NAMES[st.shops[i]]);
        py::dict town;
        town["unlocked_shops"] = shops;
        o["town"] = town;
        o["day"] = st.day;
        o["hour"] = st.hour;
        const Farm& f = st.farms[player];
        py::dict shed;
        for (int i = 0; i < N_ITEMS; ++i)
            shed[ITEM_NAMES[i]] = static_cast<int>(f.shed[i]);
        py::dict seeds;
        for (int i = 0; i < N_CROPS; ++i)
            seeds[ITEM_NAMES[i]] = static_cast<int>(f.seeds[i]);
        py::list invs;
        for (int u = 0; u < f.n_units; ++u) {
            py::dict iu;
            for (int k = 0; k < f.inv_nkeys[u]; ++k) {
                int item = f.inv_keys[u][k];
                iu[ITEM_NAMES[item]] = static_cast<int>(f.inv[u][item]);
            }
            invs.append(iu);
        }
        py::dict priv;
        priv["shed"] = shed;
        priv["seeds"] = seeds;
        priv["inventories"] = invs;
        o["private"] = priv;
        return o;
    }
    void step(const py::handle& a, const py::handle& b) {
        sim.step(conv_action(a), conv_action(b));
    }

    // ---- set_state: observe() 的逆 --------------------------------------------
    static int item_id(const std::string& n) {
        for (int i = 0; i < 12; ++i) if (n == ITEM_NAMES[i]) return i;
        return -1;
    }
    static int shop_id(const std::string& n) {
        for (int i = 0; i < 8; ++i) if (n == SHOP_NAMES[i]) return i;
        return -1;
    }
    void deser_tile(Tile& t, const py::handle& h) {
        t = Tile{};
        if (h.is_none()) { t.kind = T_EMPTY; return; }
        if (py::isinstance<py::str>(h)) {
            std::string k = h.cast<std::string>();
            t.kind = (k == "LOCKED") ? T_LOCKED : (k == "WEED" ? T_WEED : T_EMPTY);
            return;
        }
        py::dict d = h.cast<py::dict>();
        std::string k = d.contains("kind") ? d["kind"].cast<std::string>() : std::string("EMPTY");
        if (k == "PLANT") {
            t.kind = T_PLANT;
            int id = item_id(d["crop"].cast<std::string>()); t.what = (uint8_t)(id < 0 ? 0 : id);
            t.planted_day = (int16_t)d["planted_day"].cast<int>();
            t.watered_today = d["watered_today"].cast<bool>();
            t.consecutive_dry = (int8_t)d["consecutive_unwatered"].cast<int>();
            t.yield_units = (int8_t)d["yield_units"].cast<int>();
            t.max_lifespan_step = d["max_lifespan_step"].cast<int>();
            t.fertilized_until_day = (int16_t)d["fertilized_until_day"].cast<int>();
        } else if (k == "COOP" || k == "PASTURE") {
            t.kind = (k == "COOP") ? T_COOP : T_PASTURE;
            if (d.contains("animal")) {
                t.has_animal = true;
                int id = item_id(d["animal"].cast<std::string>()); t.what = (uint8_t)(id < 0 ? 0 : id);
                t.planted_day = (int16_t)d["placed_day"].cast<int>();
                t.yield_units = (int8_t)d["yield_units"].cast<int>();
                t.consecutive_dry = (int8_t)d["consecutive_unfed"].cast<int>();
                t.fed_today = d["fed_today"].cast<bool>();
                t.cared_today = d["cared_today"].cast<bool>();
                t.fertilizer_available = d["fertilizer_available"].cast<bool>();
                t.pending_care_bonus = (int8_t)d["pending_care_bonus"].cast<int>();
            }
        } else if (k == "WEED") { t.kind = T_WEED; }
        else if (k == "LOCKED") { t.kind = T_LOCKED; }
        else { t.kind = T_EMPTY; }
    }
    void deser_farm(Farm& f, const py::dict& d, int bs) {
        f.money = d["money"].cast<double>();
        f.hires_today = d.contains("hires_today") ? d["hires_today"].cast<int>() : 0;
        py::list tiles = d["tiles"];
        for (int y = 0; y < bs; ++y) { py::list row = tiles[y]; for (int x = 0; x < bs; ++x) deser_tile(f.tiles[y][x], row[x]); }
        if (d.contains("unlocked_quadrants")) f.n_quadrants = (int)py::len(d["unlocked_quadrants"]);
        py::list fm = d["farmer"]; f.pos_x[0] = (int8_t)fm[0].cast<int>(); f.pos_y[0] = (int8_t)fm[1].cast<int>();
        py::list hands = d["hands"]; int n = (int)py::len(hands);
        for (int i = 0; i < n && i + 1 < MAX_UNITS; ++i) { py::list h = hands[i]; f.pos_x[i + 1] = (int8_t)h[0].cast<int>(); f.pos_y[i + 1] = (int8_t)h[1].cast<int>(); }
        f.n_units = 1 + n;
        for (int u = 0; u < MAX_UNITS; ++u) f.inv_clear(u);
        for (int i = 0; i < N_ITEMS; ++i) { f.shed[i] = 0; }
        f.shed_total = 0;
        for (int i = 0; i < N_CROPS; ++i) f.seeds[i] = 0;
    }
    void deser_private(Farm& f, const py::dict& priv) {
        py::dict shed = priv["shed"]; f.shed_total = 0;
        for (auto kv : shed) { int id = item_id(kv.first.cast<std::string>()); if (id >= 0) { f.shed[id] = (int16_t)kv.second.cast<int>(); f.shed_total += f.shed[id]; } }
        py::dict seeds = priv["seeds"];
        for (auto kv : seeds) { int id = item_id(kv.first.cast<std::string>()); if (id >= 0 && id < N_CROPS) f.seeds[id] = (int16_t)kv.second.cast<int>(); }
        py::list invs = priv["inventories"]; int n = (int)py::len(invs);
        for (int u = 0; u < n && u < MAX_UNITS; ++u) {
            f.inv_clear(u); py::dict inv = invs[u];
            for (auto kv : inv) { int id = item_id(kv.first.cast<std::string>()); int q = kv.second.cast<int>(); if (id >= 0 && q > 0) f.inv_add(u, id, q); }   // dict 顺序 = 插入顺序 => inv_keys 复原
        }
    }
    void set_state(const py::dict& o, int player, uint64_t seed_hint, const py::object& opp_private) {
        sim.cfg.seed = seed_hint;
        State& st = sim.st;
        st.step = o["step"].cast<int>(); st.day = o["day"].cast<int>(); st.hour = o["hour"].cast<int>(); st.done = false;
        py::dict mk = o["market"]; py::dict inv = mk["inventory"];
        py::dict prc = mk["prices"];
        for (int i = 0; i < N_PRODUCTS; ++i) {
            if (inv.contains(ITEM_NAMES[i])) st.market.inventory[i] = inv[ITEM_NAMES[i]].cast<int>();
            if (prc.contains(ITEM_NAMES[i])) st.market.prices[i] = prc[ITEM_NAMES[i]].cast<int>();   // 直接复制观测价, 不调私有 refresh_prices()
        }
        py::list shops = o["town"]["unlocked_shops"]; st.n_shops = 0;
        for (size_t i = 0; i < py::len(shops) && st.n_shops < MAX_SHOP_INSTANCES; ++i) { int id = shop_id(shops[i].cast<std::string>()); if (id >= 0) st.shops[st.n_shops++] = (uint8_t)id; }
        py::list farms = o["farms"];
        for (int p = 0; p < 2; ++p) deser_farm(st.farms[p], farms[p].cast<py::dict>(), sim.cfg.board_size);
        deser_private(st.farms[player], o["private"].cast<py::dict>());
        if (!opp_private.is_none()) deser_private(st.farms[1 - player], opp_private.cast<py::dict>());
    }

    bool done() const { return sim.st.done; }
    double reward(int p) const { return sim.reward(p); }
    int step_count() const { return sim.st.step; }
};

static std::pair<double, double> run_episode_raw(const Stream& sa,
                                                 const Stream& sb,
                                                 uint64_t seed, int steps) {
    Config c;
    c.seed = seed;
    c.episode_steps = steps;
    Sim sim(c);
    Action empty;
    empty.clear();
    for (int t = 0; !sim.st.done; ++t) {
        const Action& a = (t < static_cast<int>(sa.turns.size()))
                              ? sa.turns[t] : empty;
        const Action& b = (t < static_cast<int>(sb.turns.size()))
                              ? sb.turns[t] : empty;
        sim.step(a, b);
    }
    return {sim.reward(0), sim.reward(1)};
}

PYBIND11_MODULE(kagsim, m) {
    m.doc() = "Bit-exact Kaggriculture engine (1.32.7), batch API. "
              "Based on nikital7's C++ port, hinge-patched and "
              "trace-validated.";
    py::class_<Stream>(m, "Stream")
        .def(py::init<const py::list&>())
        .def("__len__", &Stream::size);
    m.def("run_episode",
          [](const Stream& a, const Stream& b, uint64_t seed, int steps) {
              py::gil_scoped_release rel;
              return run_episode_raw(a, b, seed, steps);
          },
          py::arg("stream_a"), py::arg("stream_b"), py::arg("seed"),
          py::arg("steps") = 720);
    m.def("run_many",
          [](const std::vector<std::tuple<const Stream*, const Stream*,
                                          uint64_t>>& jobs, int steps,
             int threads) {
              // Episodes are independent and seeded independently, so this
              // parallelises with no effect on any result: job i writes only
              // out[i], the Streams are const and shared read-only, and no
              // RNG state crosses episodes. Verified by the golden tests,
              // which are bit-exact.
              std::vector<std::pair<double, double>> out(jobs.size());
              py::gil_scoped_release rel;
              unsigned hw = std::thread::hardware_concurrency();
              int n = threads > 0 ? threads
                                  : static_cast<int>(hw ? hw : 1u);
              n = std::max(1, std::min<int>(n, static_cast<int>(jobs.size())));
              if (n == 1) {
                  for (size_t i = 0; i < jobs.size(); ++i) {
                      const auto& [a, b, seed] = jobs[i];
                      out[i] = run_episode_raw(*a, *b, seed, steps);
                  }
                  return out;
              }
              std::atomic<size_t> next{0};
              std::vector<std::thread> pool;
              pool.reserve(n);
              for (int t = 0; t < n; ++t) {
                  pool.emplace_back([&] {
                      for (;;) {
                          size_t i = next.fetch_add(1,
                                                    std::memory_order_relaxed);
                          if (i >= jobs.size()) return;
                          const auto& [a, b, seed] = jobs[i];
                          out[i] = run_episode_raw(*a, *b, seed, steps);
                      }
                  });
              }
              for (auto& th : pool) th.join();
              return out;
          },
          py::arg("jobs"), py::arg("steps") = 720, py::arg("threads") = 0,
          "Play many episodes. threads=0 uses every core; 1 forces the "
          "sequential path. Results are identical either way.");
    m.def("set_fixed_shops", [](bool on) { g_fixed_shops = on; }, py::arg("on"), "A/B measurement: draw shops from an independent RNG stream (default off = bit-exact).");
    m.def("get_fixed_shops", []() { return g_fixed_shops; });
    m.def("set_shop_schedule", [](const std::vector<std::string>& names) {
        static const char* NM[] = {"BAKERY", "BRUNCH_SPOT", "FARMERS_MARKET", "ICE_CREAM_SHOP", "PET_CAFE", "PIZZA_SHOP", "SMOOTHIE_SHOP", "YARN_STORE"};
        g_shop_schedule.clear();
        for (const auto& n : names) { int id = -1; for (int i = 0; i < 8; ++i) if (n == NM[i]) id = i; if (id < 0) throw std::runtime_error("bad shop " + n); g_shop_schedule.push_back(static_cast<uint8_t>(id)); }
    }, py::arg("names"), "Fix the town shop unlock sequence (list of shop names); RNG draws still consumed. Empty list clears.");
    py::class_<Game>(m, "Game")
        .def(py::init<uint64_t, int>(), py::arg("seed"),
             py::arg("steps") = 720)
        .def("observe", &Game::observe, py::arg("player"),
             "The observation dict the real interpreter hands this seat "
             "at the current step.")
        .def("set_state", &Game::set_state, py::arg("obs"), py::arg("player"), py::arg("seed_hint") = 0, py::arg("opp_private") = py::none(),
             "observe() 的逆: 从观测重建局面(我方精确; 对手 shed/seeds/背包不可见, 可用 opp_private 覆盖)")
        .def("step", &Game::step, py::arg("action_a"), py::arg("action_b"),
             "Advance one turn with raw action dicts "
             "({farmer, hands, market}).")
        .def("reward", &Game::reward, py::arg("player"))
        .def("telemetry", &Game::telemetry, py::arg("player"),
             "Settle telemetry for one player: counters of what the engine "
             "did SILENTLY (refused purchases by op, dead sell units, shed-"
             "cap destruction, real hire cost). Instrumentation only; "
             "behaviour and parity are unaffected.")
        .def_property_readonly("done", &Game::done)
        .def_property_readonly("step_count", &Game::step_count);
    m.attr("__version__") = "0.4.0";
    m.attr("ENGINE_VERSION") = "1.32.7";
}
