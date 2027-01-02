"""Secondary motion on the local follow bone only. Input is the unmodified 30 Hz Spine export."""
from math import pi, tanh, sin, cos, exp


def bake_follow(animations, who):
    rear = who == 'roxy'
    for name, animation in animations.items():
        if name == 'idle':
            continue
        bones = animation['bones']
        keys = bones['hips']['translate']
        end = len(keys)-1
        loop = name in ('idle2', 'bigwin')
        def value(b, channel, k, i, default=0):
            track = bones.get(b, {}).get(channel)
            return track[i].get(k, default) if track else default
        # Include the shoulder twist in the chest's sideways drive. The rear
        # view follows the pelvis with only a small contribution from the turn.
        def anchor(i):
            x,y = keys[i]['x'],keys[i]['y']
            twist = value('chest','rotate','value',i)
            x += (.86 if rear else -1.9)*twist
            y += (.24 if rear else 1)*value('chest','translate','y',i)
            return x,y
        omega = 2*pi*(2.45 if rear else 2.85)
        # Exact underdamped spring step at constant target, warm up looping
        # tracks over whole cycles so the velocity also matches at the seam.
        decay = omega*.34
        freq = (omega*omega-decay*decay)**.5
        c,s = cos(freq/30),sin(freq/30)/freq
        drag = exp(-decay/30)
        def advance(x,v,target):
            d = x-target
            return (target+drag*(d*c+(v+decay*d)*s), drag*(v*c-(decay*v+omega*omega*d)*s))
        x,y = anchor(0)
        vx=vy=0
        offsets=[]
        for k in range(-3*end if loop else 0,end+1):
            i = k%end if loop else k
            ax,ay = anchor(i)
            x,vx = advance(x,vx,ax)
            y,vy = advance(y,vy,ay)
            if k<0:
                continue
            edge = 1 if loop else min(1,i/3,(end-i)/6)
            gain = edge*edge*(3-2*edge)
            if name=='idle2':
                # Blend into and out of the continuous standing cycle.
                blend = min(1, i/12, (end-i)/12)
                gain *= .48*blend*blend*(3-2*blend)
            lateral,vertical = (13,10) if rear else (6,13)
            drive = 1.6 if name == 'bigwin' else 1.2
            dx = lateral*tanh((x-ax)*(1.65 if rear else .58)*drive/lateral)*gain
            roll = .62 if name == 'cast' else .28
            dy = vertical*tanh(((y-ay)*(1.35 if rear else 1.52)+(x-ax)*roll)*drive/vertical)*gain
            offsets.append((dx,dy))
        if loop:
            offsets[-1] = offsets[0]
        result = {k:[] for k in ('translate','rotate','scale')}
        for i,(dx,dy) in enumerate(offsets):
            def add(channel, k, offset, default=0):
                return round(value('follow',channel,k,i,default)+offset,4)
            t = keys[i]['time']
            result['translate'].append(dict(time=t,x=add('translate','x',dx),y=add('translate','y',dy)))
            result['rotate'].append(dict(time=t,value=add('rotate','value',dx*.17)))
            result['scale'].append(dict(time=t,x=add('scale','x',-dy*.0012,1),y=add('scale','y',dy*.0016,1)))
        bones['follow'] = result
        print(who,name,'peak offset',*[round(max(abs(p[j]) for p in offsets),2) for j in (0,1)])
