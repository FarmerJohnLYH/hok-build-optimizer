"""Provisional level-15 Fuhe S46 arithmetic adapter. Skill coefficients sourced from public wiki."""
BASE={"ad":350,"hp":7000,"armor":350,"magicDef":170,"physPen":100}
TARGETS=((250,150,0,0.4),(600,300,2000,0.4),(1000,450,4000,0.2))
PHYSICAL,MAGIC,TRUE=0.55,0.35,0.10
ACTIVES=True
HEAL_FACTOR=.7
ONHIT=1.0
TIANHENG_AD=0.0
TIANHENG_PEN=0.0
TIANHENG_HEAL=0.0
CONTACT=.6
def prepare(data):
    global BASE,TARGETS,PHYSICAL,MAGIC,TRUE,ACTIVES,HEAL_FACTOR,ONHIT,TIANHENG_AD,TIANHENG_PEN,TIANHENG_HEAL,CONTACT
    BASE=data["base"]; sc=data.get("scenario",{})
    TARGETS=tuple(tuple(x) for x in sc.get("targets",TARGETS))
    PHYSICAL,MAGIC,TRUE=sc.get("incoming_mix",[.55,.35,.1])
    ACTIVES=sc.get("actives",True); HEAL_FACTOR=sc.get("heal_factor",.7)
    ONHIT=sc.get("onhit_efficiency",1.0)
    TIANHENG_AD=sc.get("tianheng_extra_ad",0.0); TIANHENG_PEN=sc.get("tianheng_avg_flat_pen",0.0)
    TIANHENG_HEAL=sc.get("tianheng_extra_heal",0.0); CONTACT=sc.get("contact_rate",.6)
    if TIANHENG_PEN and TIANHENG_HEAL: raise ValueError("Tianheng evolution choices are mutually exclusive")
    if abs(sum(x[3] for x in TARGETS)-1)>1e-8 or abs(PHYSICAL+MAGIC+TRUE-1)>1e-8: raise ValueError("scenario weights must sum to 1")
    if min(PHYSICAL,MAGIC,TRUE)<0 or not 0<=CONTACT<=1 or not 0<=HEAL_FACTOR<=1 or not 0<=ONHIT<=1: raise ValueError("invalid scenario rates")
def damage_factor(defense,flat=0,pct=0,shred=0):
    return 602/(602+max(0,defense*(1-shred)-flat)*(1-pct))
def compute(st,n,detail=False):
    has=n.__contains__
    hp=st.get("hp",0); ad=st.get("ad",0)+(TIANHENG_AD if has("天衡剑") else 0); ba=ad-BASE["ad"]
    h=hp-BASE["hp"]
    if has("泣血之刃"): h+=800; hp+=800   # full overflow stacks, sensitivity required
    if has("霸者重装"): hp+=.04*h; h*=1.04
    armor=st.get("armor",0); mr=st.get("magicDef",0)
    if has("破魔刀"): mr+=min(250,.5*ad)
    if has("魔女斗篷"): armor+=.15*(mr-BASE["magicDef"])
    c=min(.4,st.get("cdr",0)/100)
    a_speed=st.get("atkSpeed",0)+(10 if has("逐风") else 0)+(15 if has("影刃") else 0)
    crit=st.get("critRate",0)/100
    crit_bonus=min(.5,.2+.5*crit) if has("无尽战刃") else 0
    # Fractional rotation estimate; not an exact engine simulation. Time cap for animations.
    n1=8/(4*(1-c)); n2=8/(6*(1-c)); aa=4*(1+a_speed/200)
    strong=(2*(n1+n2)+aa)/4
    duration=.55*n1+.65*n2+.4*aa+.7*strong
    scale=min(1,8/duration); n1*=scale; n2*=scale; aa*=scale; strong*=scale
    onhits=ONHIT*(aa+2*strong)
    main=(420+.65*ba)+n1*(640+1.0*ba)+n2*(800+1.3*ba)
    strong_phys=strong*(520+2*ad+480+.75*ba)
    octant=2.5*strong*(100+.16*ba)
    phys_skill=main+octant
    phys_aa=strong_phys+aa*ad*(1+crit*(1+crit_bonus))
    # proc counts in one 8s window; one unique spellblade, not additive.
    spellblade=max(min(aa+strong,n1+n2,6.4)*(280+.4*ba) if has("冰痕之握") else 0,
                   min(aa+strong,n1+n2,8/3)*.8*ad if has("宗师之力") else 0)
    if has("寒霜袭侵"): phys_skill+=3*(270+.45*ba)
    if has("怒龙剑盾"): phys_skill+=3*.035*hp
    if has("血魔之怒"): phys_aa+=onhits*.015*hp*1.125
    if has("仁者破晓"): phys_aa+=25*onhits
    phys_skill+=spellblade
    magic=0
    if has("闪电匕首"): magic+=onhits*(80+400/3)
    if has("红莲斗篷"): magic+=.015*hp*8*.8
    if has("冰霜冲击") and ACTIVES: magic+=400
    if has("极寒风暴"): magic+=2*260
    if has("时之预言"): armor+=100+.1*st.get("ap",0); mr+=100+.1*st.get("ap",0)
    fixed=st.get("physPen",0)+(180 if has("暗影战斧") else 0)+(TIANHENG_PEN if has("天衡剑") else 0)
    pct=st.get("physPenPct",0)/100
    if has("碎星锤") and has("仁者破晓"): pct=max(.30,.15)  # conservative same named unique passive
    # average low-HP and stack uptime
    amp=(1.15 if has("强者破军") else 1)*(1.08 if has("逐风") else 1)*(1.07 if has("暴烈之甲") else 1)
    damage=0.; actual_phys_skill=0.; actual_phys_aa=0.; by_target=[]
    for tararmor,tarmr,tarbonus,w in TARGETS:
        factor=damage_factor(tararmor,fixed,pct,.10*5/7.5 if has("碎星锤") else 0)
        pm=phys_aa+(160+.07*tarbonus)*onhits if has("末世") else phys_aa
        mag=magic+(0.11*(7000+tarbonus)*2 if has("痛苦面具") else 0)
        part=(factor*(phys_skill+pm)+octant+mag*damage_factor(tarmr))*amp
        damage+=w*part; actual_phys_skill+=w*factor*phys_skill*amp; actual_phys_aa+=w*factor*pm*amp
        if detail: by_target.append(round(part,1))
    # Realizable health resources. No reflect damage, revive or fatal immunity credited.
    shield=2.5*strong*(140+.011*h)
    heal=2.5*strong*(140+.011*h)+2*n1*(100+.0075*h)
    heal+=.1*hp  # one life-gate after assumed 40% max HP loss
    if has("泣血之刃"): heal+=CONTACT*.25*actual_phys_skill
    heal+=CONTACT*st.get("physVamp",0)/100*actual_phys_aa
    if has("天衡剑"): heal+=TIANHENG_HEAL
    if has("不死鸟之眼"): heal*=1.325 # assumed average 50% missing HP
    if has("永夜守护"): heal+=.1*hp
    if has("霸者重装"): heal+=8*.005*hp
    if has("旭日初光"): shield+=500+.04*hp
    if has("冰霜冲击"): shield+=.1*hp
    if has("血魔之怒") and ACTIVES: shield+=.25*hp  # net, assuming activation at 50% current HP
    if has("炽热支配"): shield+=1000+st.get("ap",0)+.075*h
    if has("圣杯"): heal+=.04*hp
    if has("时之预言"): heal+=.2*hp # one proc available
    if has("急速战靴"): heal+=40*onhits
    if has("制裁之刃"): heal+=.6*(230+.04*hp+onhits*(60+.008*hp))
    p=damage_factor(armor,100,.30)
    m=damage_factor(mr,120,.45)
    if has("影忍之足"): p*=.88
    if has("不祥征兆"): p*=.90 # partial opponent AA speed slowdown scenario
    if has("纯净苍穹"): p*=1-.2*3/8*.5; m*=1-.2*3/8*.5
    if has("纯净苍穹") and ACTIVES: p*=1-.30*3/8; m*=1-.30*3/8
    if has("辉月") and ACTIVES: p*=1-1.5/8; m*=1-1.5/8
    # Shield used on magic portion; no impossible additional absorb on physical/true.
    magic_shield=min(800+.07*h,hp*.30) if has("魔女斗篷") else 0
    # Partial shield realization and healing discount, including over-heal and anti-heal.
    pool=hp+.8*shield+HEAL_FACTOR*heal
    factors=PHYSICAL*p+MAGIC*m+TRUE
    magic_factor=MAGIC*m
    ehp=min((pool+magic_shield)/factors, pool/(factors-magic_factor) if factors>magic_factor else float("inf"))
    used_magic_shield=min(magic_shield,ehp*magic_factor)
    if detail: return {"damage_by_target":by_target,"n1":n1,"n2":n2,"normal_attack":aa,"strong_attack":strong,"onhits":onhits,"hp_effective":hp,"armor":armor,"magic_def":mr,"bonus_ad":ba,"ad_effective":ad,"cdr_pct":c*100,"phys_pen_flat":fixed,"phys_pen_pct":100*pct,"shield_raw":shield,"healing_raw":heal,"pool":pool,"magic_shield_used":used_magic_shield,"incoming_factor":factors,"physical_damage_weighted":actual_phys_skill+actual_phys_aa}
    return damage,ehp
def score(stats,names): return compute(stats,names)
def detail(stats,names): return compute(stats,names,True)
