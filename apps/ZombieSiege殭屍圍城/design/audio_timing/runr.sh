# runr.sh <serve secs> port:json ...  like runp.sh, with the sound recorder (rec.mjs)
export PATH=/e/stake/tools/node-v22.23.1-win-x64:$PATH
S=$1; shift; mkdir -p sb/rec
(cd /d/AI-work/temp/zombie && PYTHONUTF8=1 timeout $S python E:/stake/wp/tools/local-sandbox/serve.py ZombieSiege殭屍圍城 8171 >/dev/null 2>&1) & sleep 3
cd /d/AI-work/temp/zombie/sb
for a in "$@"; do timeout $((S-6)) node rec.mjs ${a%%:*} ${a##*:}.json D:/AI-work/temp/zombie/sb 2>&1 | grep -v "until true" | cut -c1-300 & P="$P $!"; done
wait $P
