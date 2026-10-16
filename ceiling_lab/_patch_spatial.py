"""Split every line profile into (actions, moves) so the spatial term can be
parameterised:  hours(tau) = acts(tau) + MOVE_ALPHA * movs(tau),
and the per-unit-day walk becomes MOVE_FIXED instead of LOGI."""
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()

NEW_CROPS = '''
MOVE_ALPHA = 1.0      # moves charged per work-visit
MOVE_FIXED = 4.0      # moves per unit-day that do not scale with work (zone patrol)


def crop_lines(alpha=None):
    """acts / movs are kept separate; hours = acts + alpha*movs.
    Transcribed from the engine-verified action tapes (verify_lines.py)."""
    a = MOVE_ALPHA if alpha is None else alpha
    def L(acts, movs, occ, prod, use, cash, span):
        return dict(acts=acts, movs=movs,
                    hours={t: acts.get(t, 0) + a * movs.get(t, 0)
                           for t in set(acts) | set(movs)},
                    occ=occ, prod=prod, use=use, cash=cash, span=span)
    D = {}
    D["WHEAT"] = L({0: 2, 2: 1, 3: 1, 4: 2}, {0: 1, 2: 1, 3: 1, 4: 1},
                   set(range(0, 4)), {4: {"WHEAT": 4}}, {}, 10, 4)
    D["WHEAT_f"] = L({0: 2, 2: 2.25, 3: 1, 4: 2}, {0: 1, 2: 1, 3: 1, 4: 1},
                     set(range(0, 4)), {4: {"WHEAT": 6}}, {2: {"FERTILIZER": 1}}, 10, 4)
    D["CARROT"] = L({0: 2, 2: 1, 3: 2}, {0: 1, 2: 1, 3: 1},
                    set(range(0, 3)), {3: {"CARROT": 3}}, {}, 20, 3)
    D["CARROT_f"] = L({0: 2, 2: 2.25, 3: 2}, {0: 1, 2: 1, 3: 1},
                      set(range(0, 3)), {3: {"CARROT": 4}}, {2: {"FERTILIZER": 1}}, 20, 3)
    D["MELON"] = L({0: 2, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 2},
                   {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1},
                   set(range(0, 10)), {10: {"MELON": 6}}, {}, 80, 10)
    D["MELON_f"] = L({0: 2, 2: 1, 4: 1, 6: 2.25, 7: 1, 8: 1, 10: 1},
                     {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 10: 1},
                     set(range(0, 10)), {10: {"MELON": 6}}, {6: {"FERTILIZER": 1}}, 80, 10)
    D["TOMATO"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                    {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                    set(range(0, 11)), {9: {"TOMATO": 2}, 11: {"TOMATO": 2}}, {}, 50, 11)
    D["TOMATO_f"] = L({0: 2, 2: 1, 4: 1, 6: 1, 7: 2.25, 8: 1, 9: 2, 10: 2.25, 11: 1},
                      {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                      set(range(0, 11)), {9: {"TOMATO": 4}, 11: {"TOMATO": 4}},
                      {7: {"FERTILIZER": 1}, 10: {"FERTILIZER": 1}}, 50, 11)
    D["STRAW"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 10: 1, 12: 1, 14: 1, 16: 1},
                   {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 10: 1, 12: 1, 14: 1, 16: 1},
                   set(range(0, 16)), {16: {"STRAWBERRY": 4}}, {}, 100, 16)
    D["STRAW_f"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 9: 2.25, 11: 1, 12: 1,
                      13: 2.25, 15: 1, 16: 1},
                     {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 11: 1, 12: 1, 13: 1,
                      15: 1, 16: 1},
                     set(range(0, 16)), {12: {"STRAWBERRY": 4}, 16: {"STRAWBERRY": 4}},
                     {9: {"FERTILIZER": 1}, 13: {"FERTILIZER": 1}}, 100, 16)
    return D
'''

start = s.index('def crop_lines():')
end = s.index('def animal_profile(')
s = s[:start] + NEW_CROPS.strip() + '\n\n\n' + s[end:]

# animal profile: separate acts and moves too
s = s.replace(
    '        hours[d] = 7.0 if tau == 0 else (4.0 if care else 3.0)',
    '        # tau 0: PICKUP + BUILD + PLACE (3 acts) + the daily block\n'
    '        acts_d = (3.0 if tau == 0 else 0.0) + (3.0 if care else 2.0)\n'
    '        hours[d] = acts_d + alpha * 1.0')
s = s.replace(
    '                hours[d + 1] = hours.get(d + 1, 0) + 1.0',
    '                hours[d + 1] = hours.get(d + 1, 0) + 1.0   # the HARVEST action')
s = s.replace('def animal_profile(kind, place_day, care=True):',
              'def animal_profile(kind, place_day, care=True, alpha=None):\n'
              '    alpha = MOVE_ALPHA if alpha is None else alpha')

# solve_daily signature + use
s = s.replace(
    "                fix_plan=None, hands_cap=None, elastic=False, yield_mult=1.0,\n"
    "                verbose=False):",
    "                fix_plan=None, hands_cap=None, elastic=False, yield_mult=1.0,\n"
    "                move_alpha=None, move_fixed=None, verbose=False):")
s = s.replace(
    "    CL = crop_lines()\n    if yield_mult != 1.0:",
    "    alpha = MOVE_ALPHA if move_alpha is None else move_alpha\n"
    "    walk = (MOVE_FIXED if move_fixed is None else move_fixed)\n"
    "    logi = walk\n"
    "    CL = crop_lines(alpha)\n"
    "    _AP = {(A, d): animal_profile(A, d, True, alpha)\n"
    "           for A in ('GOOSE', 'COW', 'SHEEP') for d in range(NDAY)}\n"
    "    if yield_mult != 1.0:")
s = s.replace('_APROF[(A, d)]', '_AP[(A, d)]')
s = s.replace('_AP[(A, d)] = {', '_APROF[(A, d)] = {')   # guard (no-op)
open(p, 'w').write(s)
print('patched spatial parameterisation')
