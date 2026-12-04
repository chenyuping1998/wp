#!/bin/zsh
D=../selfcheck-1118
dr() { local name=$1; shift; node drive.mjs --out $D --name $name "$@" > $D/$name.log 2>&1; echo "$name done"; }
adm() { curl -s -X POST http://localhost:4312/__admin -d "$1" > /dev/null; }
SPL='click:512,450|wait:2500'
LV='"levels":[0.1,0.2,0.5,1,2,5,10,20,50,100],"def":1,"min":null,"max":null,"round":null'
# [222] buy cards at balance 50 (both buys unaffordable at 1.00)
adm "{\"balance\":50,$LV,\"seq\":[\"zero\"],\"social\":false}"
dr t222b --size 1024x576 --steps "reset|$SPL|click:150,515|wait:1500|wheel:512,350,500|wait:800|shot:buy|click:296,389|wait:1200|shot:click1|click:727,389|wait:1200|shot:click2|log"
# [31] super confirm
adm "{\"balance\":1000,\"seq\":[\"zero\"]}"
dr t31 --size 1024x576 --steps "reset|$SPL|click:150,515|wait:1500|wheel:512,350,500|wait:800|click:727,389|wait:1500|shot:confirm|log"
# [194] mobile touch spin
adm "{\"seq\":[\"smallWin\"]}"
dr t194 --size 425x812 --mobile --steps "reset|click:212,650|wait:2500|click:209,681|wait:8000|shot:after|log"
# social XGC: base, bet menu, buy + confirm, autoplay, menu, info, paytable, settings
adm "{\"balance\":1000,$LV,\"seq\":[\"bigWin\"],\"social\":true}"
dr u1 --size 1024x576 --q 'currency=XGC&lang=en&social=true' --steps "reset|audit:splash|$SPL|audit:base|click:645,515|wait:1200|audit:betmenu|key:Escape|wait:800|click:150,515|wait:1500|audit:buy|wheel:512,350,500|wait:800|audit:buyscroll|shot:buy|click:296,389|wait:1500|audit:confirm|shot:confirm|key:Escape|wait:1000|key:Escape|wait:800|click:883,493|wait:1200|audit:autoplay|key:Escape|wait:800|click:245,515|wait:1000|audit:menu|click:272,296|wait:1500|audit:info|key:Escape|wait:800|click:245,515|wait:1000|click:289,333|wait:1500|audit:paytable|shot:paytable|key:Escape|wait:800|click:245,515|wait:1000|click:288,370|wait:1500|audit:settings|key:Escape|wait:800|key:Space|wait:9000|audit:bigwin|shot:bigwin|wait:12000|audit:afterbig|auditall"
# social XGC: a bought feature, audited at the intro, mid-feature and the end plaque
adm "{\"balance\":1000,\"seq\":[\"bonusPlain\"]}"
dr u2 --size 1024x576 --q 'currency=XGC&lang=en&social=true' --steps "reset|$SPL|click:150,515|wait:1500|wheel:512,350,500|wait:800|click:296,389|wait:1500|click:512,330|wait:5000|audit:fsintro|shot:fsintro|wait:15000|audit:fsmid|shot:fsmid|wait:40000|audit:fs55|shot:fs55|wait:20000|audit:fs75|shot:fs75|wait:15000|audit:fs90|shot:fs90|log"
# social low balance notice
adm "{\"balance\":0.5,\"seq\":[\"zero\"]}"
dr u3 --size 1024x576 --q 'currency=XGC&lang=en&social=true' --steps "reset|$SPL|key:Space|wait:1500|audit:lowbal|shot:lowbal"
adm "{\"balance\":1000,\"social\":false}"
# replay: base USD, bonus EUR/fr/5.00, super XSC social at 400x225
RP='http://localhost:4311/?replay=true&game=hypno-monkey&version=4&rgs_url=http://localhost:4312&device=desktop'
dr p1 --size 1024x576 --url "$RP&mode=BASE&event=1&currency=USD&amount=1000000&lang=en" --steps "reset|wait:3000|shot:card|click:512,450|wait:2500|shot:card2|click:512,300|wait:12000|shot:end|log"
dr p2 --size 1024x576 --url "$RP&mode=BONUS&event=2&currency=EUR&amount=5000000&lang=fr" --steps "reset|wait:3000|click:512,450|wait:2500|shot:card|log"
dr p3 --size 400x225 --url "$RP&mode=SUPER&event=3&currency=XSC&amount=1000000&lang=en&social=true" --steps "reset|wait:3000|click:200,180|wait:2500|audit:card|shot:card|click:200,120|wait:6000|audit:playing|shot:playing|log"
# centring audit, desktop and mobile
dr v1 --size 1024x576 --steps "$SPL|center:x=glyphs|click:883,493|wait:1200|center:x=html|key:Escape|wait:800|click:645,515|wait:1200|center:x=html|key:Escape|wait:800|click:150,515|wait:1500|center:x=html|wheel:512,350,500|wait:800|click:296,389|wait:1500|center:x=html"
dr v2 --size 425x812 --mobile --steps "click:212,650|wait:2500|center:x=glyphs|shot:base"
echo battery2 done
