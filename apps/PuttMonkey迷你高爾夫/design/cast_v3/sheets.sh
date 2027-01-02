# sheets.sh <rig folder> <out folder> <fps> <scale> <columns> clips...   one sheet per clip, all in one go
d=$1; o=$2; f=$3; s=$4; c=$5; shift 5; jobs=()
for n in "$@"; do node sheet.mjs "$d" "$n" "$o/f_$n" "$f" & jobs+=("$o/f_$n" "$o/$n.png" "$s" "-310,-20,310,920" "$c" mid --); done; wait
"${PY:-python}" render.py "${jobs[@]}"
