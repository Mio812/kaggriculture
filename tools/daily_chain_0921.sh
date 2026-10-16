#!/bin/bash
# 每日链 v3(0921, USER「每天的变动和分析的正确性要保证」)。⛔ 本链不提交任何东西。由 Windows 任务计划 09:30 触发(wsl.exe), 不依赖 Claude 会话。
#   [0] 自检(现役包 md5 / 磁盘)→ [1] kernel_watch(≤3 拉取, 新版自动提取 + 绑入口)→ [2] 天梯读数(两票各 1 次 ListEpisodes, 分段 + 最近 24h 窗)
#   → [3] 拉回放(h16 负 6 胜 4, h8 负 4;日预算 ≤20)→ [4] 真局回归集(现役 + 候选, 配对 翻胜/翻负/原胜局)→ [5] 新公开版 → 现役 K=4 256 局配对尺
#   → 报告 index/daily_report_<日期>.md(每个数带 来源/时间/K/n)。任何步骤失败写 FAIL 不静默。
set -u
export PYTHONIOENCODING=utf-8 FIX_SHOPS=1
PY=/home/mio/lz/bin/python; KG=/home/mio/lz/bin/kaggle; ROOT=/mnt/d/kaggle/kaggriculture; IDX=/mnt/d/kaggle/data/index; AN=/mnt/d/kaggle/data/analysis; DEV=/home/mio/kaggriculture/dev
export KAGGLE_API_TOKEN=$(cat ~/.kaggle/access_token)
DAY=${1:-$(date +%F)}; LOG=$IDX/daily_$DAY.log; REP=$IDX/daily_report_$DAY.md
exec 9>"$IDX/.daily_chain.lock"; if ! flock -n 9; then echo "另一实例在跑, 退出(锁 $IDX/.daily_chain.lock)"; exit 0; fi   # 0923: 09:30 与 13:30 两个任务并发写同一报告 ⇒ 文件被截断错乱, 加文件锁
if [ -z "${FORCE:-}" ] && [ -f "$REP" ] && tail -2 "$REP" | grep -q "^- 完成"; then echo "今日报告已完成, 跳过($REP)"; exit 0; fi   # 0923: 加了 13:30 补跑任务 ⇒ 幂等
LIVE="${LIVE:-56624172:h50 56608433:h49}"; EXTRA_LOST="${EXTRA_LOST:-56597203}"; CANDS="${CANDS:-}"; FETCH=${FETCH:-1}; NP=${NP:-8}
cd $ROOT
{
echo "# 每日报告 $DAY  $(date -u '+%F %T UTC')  (daily_chain_0921.sh;⛔ 不提交)"
echo "## [0] 自检"
for kv in $LIVE; do S=${kv%%:*}; T=${kv##*:}; F=$DEV/sub_vT7${T}_tet.py; [ -f $F ] && echo "- 现役 $S = $T md5 $(md5sum $F | cut -c1-8) $(stat -c %s $F) B" || echo "- FAIL 现役包缺失 $F"; done
echo "- 磁盘 D: $(df -h /mnt/d | tail -1 | awk '{print $4" 可用"}');今日 API 台账: 回放(24h 内新文件)$(find /mnt/d/kaggle/data/ladder_* -maxdepth 1 -name "[0-9]*.json" -mmin -1440 2>/dev/null | wc -l) / kernels pull $(grep "$(date -u +%F)" $IDX/api_ledger.jsonl | grep -c kernels_pull)"
echo "## [1] 公开 kernel 换代($(date -u '+%T UTC'))"
AUTO_PULL=1 PULL_CAP=3 BASE=$DEV/ext_thomas_v13.py timeout 900 $PY tools/kernel_watch.py 2>&1 | grep -v "screen size" | head -40 || echo "- FAIL kernel_watch"
NEW_EXT=$(find $DEV -maxdepth 1 -name 'ext_*.py' -mmin -90 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\n' ' ')
echo "- 本次运行新提取的底座文件(90 min 内): ${NEW_EXT:-无}"
echo "## [2] 天梯读数(每票 1 次 ListEpisodes)"
for kv in $LIVE; do S=${kv%%:*}; T=${kv##*:}
  timeout 600 $PY tools/ladder_readout.py $S 0 2>&1 | grep -v "screen size" | grep -E "局数|评分轨迹|段:" | cut -c1-200 | sed "s/^/- [$T $S] /"
  $PY - <<PY
import json, collections, datetime
try:
    rows = json.load(open('/mnt/d/kaggle/data/ladder_$S/rows.json')); rows.sort(key=lambda r: r['end'])
    def band(x): return '<2400' if x < 2400 else ('2400-2600' if x < 2600 else ('2600-2700' if x < 2700 else ('2700-2800' if x < 2800 else '2800+')))
    cut = (datetime.datetime.utcnow() - datetime.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%S')
    rec = [r for r in rows if r['end'] >= cut]
    for label, sub in (('全部', rows), ('最近 24h', rec)):
        by = collections.defaultdict(lambda: [0, 0, 0.0])
        for r in sub:
            b = band(float(r['opp_score'])); w = r['my_reward'] > r['opp_reward']; by[b][0] += 1; by[b][1] += w; by[b][2] += r['my_reward'] - r['opp_reward']
        print('- [$T] %s %d 局: ' % (label, len(sub)) + ' | '.join('%s %d/%d (%+.0f)' % (k, v[1], v[0], v[2] / v[0]) for k, v in sorted(by.items())))
    if rows: print('- [$T] 当前分 %.0f(最近一局 %s UTC)' % (rows[-1]['my_score'], rows[-1]['end'][:16]))
except Exception as e: print('- FAIL 读数汇总 $T:', str(e)[:80])
PY
done
if [ "$FETCH" = "1" ]; then
  echo "## [3] 拉回放(负局优先;日预算 ≤20)"
  USED=$(find /mnt/d/kaggle/data/ladder_* -maxdepth 1 -name '[0-9]*.json' -mmin -1440 2>/dev/null | wc -l)   # 今日已下回放数 = 24h 内新回放文件
  for _w in $(seq 1 20); do [ "$USED" -lt 8 ] && break; sleep 60; USED=$(find /mnt/d/kaggle/data/ladder_* -maxdepth 1 -name '[0-9]*.json' -mmin -1440 2>/dev/null | wc -l); done   # 0927: 日链与前一天同一时刻开跑 ⇒ 等 24h 窗口滚过(最多 20 min), 不突破 ≤20/24h
  LEFT=$((20 - USED)); echo "- 回放额度:24h 内已用 $USED, 剩 $LEFT"   # 0928: 按剩余额度分配(原「<8 才拉」全有全无, 前一日超拉 8 局会让整段跳过)
  if [ "$LEFT" -ge 6 ]; then
    NX=2; [ "$LEFT" -lt 12 ] && NX=0
    for S in $EXTRA_LOST; do [ $NX -gt 0 ] && $PY tools/fetch_lost_eps.py $S $NX 2>&1 | grep -v "screen size" | tail -1 | sed "s/^/- [退役 $S 大负局] /"; done
    PER=$(( (LEFT - NX) / 2 )); NL=$(( PER * 5 / 8 )); NW=$(( PER - NL ))
    for kv in $LIVE; do S=${kv%%:*}; T=${kv##*:}
      $PY tools/fetch_lost_eps.py $S $NL 2>&1 | grep -v "screen size" | tail -1 | sed "s/^/- [$T] /"; [ $NW -gt 0 ] && $PY tools/fetch_won_eps.py $S $NW 2>&1 | grep -v "screen size" | tail -1 | sed "s/^/- [$T] /"; done
  else echo "- 跳过:今日已用回放 $USED"; fi
fi
echo "## [4] 真局回归集(现役 + 候选, 逐美元重放原局种子/店序/对手真带)"
PK=""; for kv in $LIVE; do T=${kv##*:}; PK="$PK,$DEV/sub_vT7${T}_tet.py"; done; for T in $CANDS; do PK="$PK,$DEV/sub_vT7${T}_tet.py"; done; PK=${PK#,}
SUBS=${SUBS:-56461605,56419210,56344967,56323957,56294472,56292293,56279580,56271267,56266728,56254179} PKGS=$PK NPROC=$NP timeout 3000 $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-90 | sed 's/^/- /' || echo "- FAIL loss_regression"
$PY - <<PY
import json, glob, os
AN = '/mnt/d/kaggle/data/analysis'; tags = [kv.split(':')[1] for kv in '$LIVE'.split()] + [t for t in '$CANDS'.split() if t]
R = {}
for t in tags:
    f = '%s/lossreg_sub_vT7%s_tet.json' % (AN, t)
    if os.path.exists(f): R[t] = {r['ep']: r for r in json.load(open(f))}
for t, X in R.items():
    ow = [k for k in X if X[k].get('orig', 0) > 0]; lost = [(k, str(X[k]['opp'])[:12], int(X[k]['orig']), int(X[k]['new'])) for k in ow if X[k]['new'] <= 0]
    print('- %s: 胜 %d/%d;原胜局 %d 保住 %d;翻负: %s' % (t, sum(1 for k in X if X[k]['new'] > 0), len(X), len(ow), len(ow) - len(lost), lost or '无'))
base = tags[0]
for t in tags[1:]:
    if base in R and t in R:
        X, B = R[base], R[t]; ks = sorted(set(X) & set(B))
        if ks: print('- 配对 %d: %s 胜 %d / %s 胜 %d | 只 %s %d 只 %s %d | 差额均(%s−%s) %+.0f' % (len(ks), base, sum(1 for k in ks if X[k]['new'] > 0), t, sum(1 for k in ks if B[k]['new'] > 0), base, sum(1 for k in ks if X[k]['new'] > 0 and B[k]['new'] <= 0), t, sum(1 for k in ks if B[k]['new'] > 0 and X[k]['new'] <= 0), t, base, sum(B[k]['new'] - X[k]['new'] for k in ks) / len(ks)))
PY
if [ -n "${NEW_EXT:-}" ]; then
  echo "## [5] 新公开版 vs 现役(K=4 256 局, 同店序配对)"
  T0=$(echo $LIVE | awk '{print $1}' | cut -d: -f2)
  for E in $NEW_EXT; do TAG=${E#ext_}; TAG=${TAG%.py}
    OPP=$DEV/$E OUT=$AN/panel_${TAG}_$T0 NAME=panel_${TAG}_$T0 K=4 NPROC=$NP timeout 3000 $PY intent/record_live_pool.py $DEV/sub_vT7${T0}_tet.py 2>&1 | grep "对手胜" | cut -c1-160 | sed "s/^/- [$T0 vs $TAG] /" || echo "- FAIL pool $TAG"
  done
fi
echo "## 口径"
echo "- 天梯:分段胜率 = 对手赛前分段;±12 pp 分辨力(150-300 局/臂);最近 24h 窗为人群换代信号。"
echo "- 回归集:冻结对手真带 ⇒ 翻胜是必要非充分;翻负(原胜局变负)= 否决项, 但 |差额| < 1k 的翻负可能是再选预算(8 s 时限, 机器不同评估数不同)的非确定性, 要看差额大小。"
echo "- 池尺:K=4 同店序配对(seed→店序随 K 变, ⛔ 不同 K 不可配对);面板 ≈ 天梯 2400-2600 段偏高;2800+ 无诚实仪器。"
echo "- 完成 $(date -u '+%F %T UTC')"
} > $REP 2>&1
cp $REP $LOG; tail -5 $REP
