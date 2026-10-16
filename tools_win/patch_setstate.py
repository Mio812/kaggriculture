# 给 kagsim 加 Game.set_state(obs, player, seed_hint): observe() 的逆运算(0905, 在线规划的地基; 与 r5 无关)
# 我方 farm 从 obs['farms'][player] + obs['private'] 精确重建; 对手 farm 从可见字段重建, 其 shed/seeds/背包不可见 => 置零(或由调用方传入 opp_private 覆盖)。
import io, re, sys
P = '/home/mio/kaggriculture/kaggriculture-cppsim/python/kagsim.cpp'
s = io.open(P, encoding='utf-8').read()
if 'void set_state(' in s:
    print('set_state 已存在, 跳过'); sys.exit(0)

CPP = r'''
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
        for (int i = 0; i < N_ITEMS; ++i) f.shed[i] = 0; f.shed_total = 0;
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
        for (int i = 0; i < N_PRODUCTS; ++i) if (inv.contains(ITEM_NAMES[i])) st.market.inventory[i] = inv[ITEM_NAMES[i]].cast<int>();
        sim.refresh_prices();
        py::list shops = o["town"]["unlocked_shops"]; st.n_shops = 0;
        for (size_t i = 0; i < py::len(shops) && st.n_shops < MAX_SHOP_INSTANCES; ++i) { int id = shop_id(shops[i].cast<std::string>()); if (id >= 0) st.shops[st.n_shops++] = (uint8_t)id; }
        py::list farms = o["farms"];
        for (int p = 0; p < 2; ++p) deser_farm(st.farms[p], farms[p].cast<py::dict>(), sim.cfg.board_size);
        deser_private(st.farms[player], o["private"].cast<py::dict>());
        if (!opp_private.is_none()) deser_private(st.farms[1 - player], opp_private.cast<py::dict>());
    }
'''
anchor = '    bool done() const { return sim.st.done; }'
assert s.count(anchor) == 1, 'anchor'
s = s.replace(anchor, CPP + '\n' + anchor)
bind_anchor = '        .def("step", &Game::step, py::arg("action_a"), py::arg("action_b"),'
assert s.count(bind_anchor) == 1, 'bind anchor'
s = s.replace(bind_anchor, '        .def("set_state", &Game::set_state, py::arg("obs"), py::arg("player"), py::arg("seed_hint") = 0, py::arg("opp_private") = py::none(),\n             "observe() 的逆: 从观测重建局面(我方精确; 对手 shed/seeds/背包不可见, 可用 opp_private 覆盖)")\n' + bind_anchor)
io.open(P, 'w', encoding='utf-8').write(s)
print('patched python/kagsim.cpp: set_state 已加入')
