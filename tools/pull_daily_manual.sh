#!/bin/bash
# 0924 日包手动拉取(USER 审计:同一步骤 10 天内静默停摆两次, 根因族 = 自动化依赖活着且未被阻塞的会话;6 天内不修根因, 改人工清单)。
#   做三件事:① 榜面快照(1 次轻量调用)② 拉最近 N 天里还没在盘的官方日包(kaggle/kaggriculture-episodes-YYYY-MM-DD, ~20 GB/天, 当天未发布 404/403 正常)
#            ③ 在 index/DAILY_PULL_CHECKLIST.md 追加一行打勾。⛔ 不剪枝(删除不可逆, USER 未批);⛔ 不提交。
#   用法: bash tools/pull_daily_manual.sh [今天日期 YYYY-MM-DD] [天数 N=2]
set -u
cd /mnt/d/kaggle/kaggriculture
TODAY=${1:-$(date +%F)}; N=${2:-2}; CK=/mnt/d/kaggle/data/index/DAILY_PULL_CHECKLIST.md
export KAGGLE_API_TOKEN=$(cat ~/.kaggle/access_token) >/dev/null 2>&1
OUT=$(WIN_DAYS=$N /home/mio/lz/bin/python -c "
import sys; sys.argv=['x']; sys.path.insert(0,'tools')
import daily_top as D
s = D.step1_leaderboard('$TODAY'); g, m = D.step2_packs('$TODAY')
print('SNAP', str(s)[:60]); print('GOT', ' '.join(g)); print('MISS', ' '.join(m))
" 2>&1)
echo "$OUT" | tail -4
GOT=$(echo "$OUT" | grep '^GOT' | cut -c5-); MISS=$(echo "$OUT" | grep '^MISS' | cut -c6-)
[ -f "$CK" ] || printf '# 日包人工清单(0924 起;每天跑一次 tools/pull_daily_manual.sh 并确认这里多一行)\n\n| 运行时刻 | 在盘日包 | 缺(未发布/失败) | 榜面快照 |\n|---|---|---|---|\n' > "$CK"
echo "| $(date '+%m-%d %H:%M') | ${GOT:-无} | ${MISS:-无} | $(ls -t /mnt/d/kaggle/data/index/leaderboard_*.json 2>/dev/null | head -1 | xargs -r basename) |" >> "$CK"
echo "已打勾 → $CK"; tail -2 "$CK"
