#!/bin/zsh
# Engine self-check battery for Hypno Monkey front v20 (staged upload/HypnoMonkey = published), 2026-11-18.
# Needs qa-1118/mockrgs.mjs running (:4311 static, :4312 RGS). Run from qa/qa-1118.
D=../selfcheck-1118
dr() { local name=$1; shift; node drive.mjs --out $D --name $name "$@" > $D/$name.log 2>&1; echo "$name done"; }
A='http://localhost:4312/__admin'
adm() { curl -s -X POST $A -d "$1" > /dev/null; }
SPL='click:512,450|wait:2500'
# [183][228][221] base flow: two 0x rounds then a win; space bar only
adm '{"balance":1000,"levels":[0.1,0.2,0.5,1,2,5,10,20,50,100],"def":1,"min":null,"max":null,"round":null,"seq":["zero","zero","smallWin"],"social":false}'
dr s183 --size 1024x576 --steps "reset|$SPL|key:Space|wait:6000|key:Space|wait:6000|key:Space|wait:9000|shot:after|log"
# [242] short custom ladder 1.00-3.00, default 2.00
adm '{"levels":[1,1.5,2,2.5,3],"def":2,"min":1,"max":3,"seq":["zero"]}'
dr s242 --size 1024x576 --steps "reset|$SPL|shot:open|click:718,505|click:718,505|click:718,505|click:718,505|wait:500|shot:top|click:718,530|click:718,530|click:718,530|click:718,530|click:718,530|click:718,530|wait:500|shot:bottom|click:645,515|wait:1200|shot:menu|key:Escape|wait:800|key:Space|wait:6000|log"
# [187] active round at 2.50 (default 1.00)
adm '{"levels":[0.1,0.2,0.5,1,2,2.5,5,10],"def":1,"min":null,"max":null,"round":{"mode":"base","amount":2.5,"key":"smallWin"},"seq":["zero"]}'
dr s187 --size 1024x576 --boot 12000 --steps "reset|$SPL|wait:9000|shot:resumed|key:Space|wait:6000|shot:next|log"
adm '{"round":null}'
# [222] balance 0.50 at a 1.00 bet: button, space, buy menu
adm '{"balance":0.5,"levels":[0.1,0.2,0.5,1,2,5,10,20,50,100],"def":1,"seq":["zero"]}'
dr s222 --size 1024x576 --steps "reset|$SPL|click:805,515|wait:1500|shot:btn|key:Space|wait:1500|shot:space|click:150,515|wait:1500|wheel:512,350,500|wait:800|shot:buy|click:296,389|wait:1200|shot:buyclick|log"
# [222] space held 22 s at balance 2.50, bet 1.00: must stop after two plays
adm '{"balance":2.5,"seq":["zero"]}'
dr s222h --size 1024x576 --steps "reset|$SPL|hold:Space,22000|wait:3000|shot:after|log"
# [274] invalid rgs_url
dr s274 --size 1024x576 --url 'http://localhost:4311/?sessionID=sc&rgs_url=example.com&device=desktop&demo=false&currency=USD&lang=en' --steps "wait:3000|shot:err"
# [104][31] autoplay panel and the buy confirm: no play may leave
adm '{"balance":1000,"seq":["zero"]}'
dr s104 --size 1024x576 --steps "reset|$SPL|click:883,493|wait:1200|shot:auto|key:Escape|wait:800|click:150,515|wait:1500|wheel:512,350,500|wait:800|click:296,389|wait:1500|shot:confirm|key:Escape|wait:800|click:150,515|wait:1500|wheel:512,350,500|wait:800|click:727,389|wait:1500|shot:confirm2|log"
# [219] currencies
for c in EUR CAD MXN JPY; do dr c$c --size 1024x576 --q "currency=$c&lang=en" --steps "reset|$SPL|key:Space|wait:7000|shot:cur"; done
# [273] sub-cent: bet 0.01, 0.2x
adm '{"levels":[0.01,0.02,0.05,0.1,1],"def":0.01,"seq":["subCent"]}'
dr s273 --size 1024x576 --steps "reset|$SPL|key:Space|wait:2600|shot:a|wait:700|shot:b|wait:700|shot:c|wait:3000|shot:d|log"
adm '{"levels":[0.1,0.2,0.5,1,2,5,10,20,50,100],"def":1,"seq":["smallWin"]}'
# [193][195][194][227] sizes (one spin each) + scroll probe
dr z1024 --size 1024x576 --steps "$SPL|scroll|key:Space|wait:7000|shot:game"
dr z400 --size 400x225 --steps "shot:splash|click:200,180|wait:2500|scroll|key:Space|wait:7000|shot:game"
dr z800 --size 800x450 --steps "shot:splash|click:400,360|wait:2500|scroll|key:Space|wait:7000|shot:game"
dr z425 --size 425x812 --mobile --q 'currency=USD&lang=en' --steps "shot:splash|click:212,650|wait:2500|scroll|shot:base"
# [239][240] English rules text and lang=zz
dr r239 --size 1024x576 --steps "$SPL|click:245,515|wait:1000|click:272,296|wait:1500|shot:info|text|key:Escape|wait:800|click:245,515|wait:1000|click:289,333|wait:1500|shot:paytable|text|key:Escape|wait:800|click:245,515|wait:1000|click:288,370|wait:1500|shot:settings"
dr r240 --size 1024x576 --q 'currency=USD&lang=zz' --steps "shot:splash|$SPL|shot:base|click:245,515|wait:1000|click:272,296|wait:1500|shot:info"
echo battery done
