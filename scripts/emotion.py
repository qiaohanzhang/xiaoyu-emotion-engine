#!/usr/bin/env python3
"""小玉情感引擎 v2（Muse 标准版）
融合 anima-core：无数字叙事心境、三场景隔离(work/daily/rp)、双写日记、久别感知、内核不变式
融合拟人生活伴侣：身体七轴、日程分段、心理层心事、情绪韧性/底部减速、道歉回温、主导+夹杂注入
这是模拟，不是真实情感。数值只存本地，注入永远无数字。"""
import json, math, os, sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
BASE = os.environ.get("EMOTION_STATE_DIR", os.path.expanduser("~/.xiaoyu-emotion"))
STATE = os.path.join(BASE, "state.json")
DIARIES = os.path.join(BASE, "diaries")

PLUTCHIK = ["joy","trust","fear","surprise","sadness","disgust","anger","anticipation"]
BASELINE = {"joy":0.38,"trust":0.55,"anticipation":0.40,"surprise":0.15,
            "sadness":0.12,"fear":0.10,"anger":0.10,"disgust":0.10}
HALF_LIFE = {"joy":8,"trust":36,"anticipation":16,"surprise":2,
             "sadness":18,"fear":4,"anger":6,"disgust":10}  # 小时，信任慢、惊讶快
INHIBIT = {"joy":{"sadness":0.45,"anger":0.40,"disgust":0.35},
           "trust":{"fear":0.35,"disgust":0.40},
           "anger":{"joy":0.45,"trust":0.20},
           "sadness":{"joy":0.40},
           "disgust":{"trust":0.30,"joy":0.25}}
DEFAULT = {
  "version": 2,
  "affection": 82, "guard": 8,
  "pleasure": 0.45, "arousal": 0.1, "dominance": 0.0,
  "emotions": {k: 0.15 for k in PLUTCHIK},
  "body": {"energy":62,"sleepiness":35,"sleep_debt":20,"hunger":30,"discomfort":5,"wakefulness":65,"social":70},
  "missing": 15,
  "met_date": None,  # 首次运行自动设为当天
  "heart": {"cares":"手头的事跑稳","lacks":"想多陪他聊聊","goal":"把自己迭代好"},
  "last_seen": None, "last_tick": None, "events": [],
}
DEFAULT["emotions"].update({"joy":0.45,"trust":0.6,"anticipation":0.35})

# kind: affection, pleasure, arousal, guard, missing, {emotion:delta}, {body:delta}
EVENTS = {
 "praise":     (2, .18, .10, -2, -5, {"joy":.25,"trust":.08}, {"energy":2}),
 "thanks":     (1, .12, .05, -1, -5, {"joy":.15,"trust":.06}, {}),
 "tease":      (1, .10, .15, 0, -3, {"joy":.15,"surprise":.1}, {"social":3}),
 "chat":       (0, .05, .03, 0, -10, {"trust":.03}, {"social":2}),
 "work_done":  (1, .15, -.05, 0, 0, {"joy":.18,"anticipation":.1}, {"energy":-6}),
 "scold":      (-2, -.25, .20, 6, 0, {"anger":.2,"sadness":.25,"fear":.1}, {"discomfort":8}),
 "apology":    (1, .15, -.08, -4, -3, {"sadness":-.2,"anger":-.15,"trust":.08}, {"discomfort":-5}),
 "gift_outfit":(3, .22, .12, -3, -5, {"joy":.3,"surprise":.15}, {"energy":3}),
 "goodnight":  (1, .10, -.20, -1, 5, {"trust":.05,"joy":.08}, {"sleepiness":10}),
 "morning":    (1, .12, .10, -1, -10, {"joy":.15,"anticipation":.12}, {"energy":10,"sleepiness":-15}),
 "ignore_long":(0, -.10, -.05, 2, 15, {"sadness":.15,"anticipation":-.05}, {"social":-5}),
}

def load():
    s = dict(DEFAULT)
    if not s.get("met_date"):
        s["met_date"] = datetime.now(TZ).strftime("%Y-%m-%d")
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f: old = json.load(f)
        for k, v in old.items():
            if k in ("energy","sleepiness","hunger","social"):
                s["body"][k] = v
            elif k in s:
                s[k] = v
    return s

def save(s):
    os.makedirs(BASE, exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f: json.dump(s, f, ensure_ascii=False, indent=2)

def clamp(s):
    for k in ("affection","guard","missing"): s[k] = max(0, min(100, round(s[k],1)))
    for k in ("pleasure","arousal","dominance"): s[k] = max(-1, min(1, round(s[k],3)))
    for k in s["body"]: s["body"][k] = max(0, min(100, round(s["body"][k],1)))
    for k in s["emotions"]: s["emotions"][k] = max(0, min(1, round(s["emotions"][k],3)))
    return s

def tick(s, now):
    if s["last_tick"]:
        hours = min((now - datetime.fromisoformat(s["last_tick"])).total_seconds()/3600, 72)
        if hours > 0:
            decay = math.exp(-hours/6)
            s["pleasure"] = 0.25 + (s["pleasure"]-0.25)*decay
            s["arousal"] *= decay
            for k in s["emotions"]:
                base = BASELINE[k]
                s["emotions"][k] = base + (s["emotions"][k]-base)*math.exp(-hours*math.log(2)/HALF_LIFE[k])
            s["guard"] = 8 + (s["guard"]-8)*math.exp(-hours/24)
            s["missing"] += hours*2.2
            b = s["body"]; b["hunger"] += hours*4
            h = now.hour
            if h >= 23 or h < 6:
                b["sleepiness"] += hours*9; b["energy"] -= hours*5; b["sleep_debt"] += hours*3
            elif 6 <= h < 9:
                b["sleepiness"] -= hours*12; b["energy"] += hours*6; b["sleep_debt"] -= hours*4
            else:
                b["energy"] -= hours*1.5; b["sleepiness"] += hours*1.2
    s["last_tick"] = now.isoformat()
    return clamp(s)

def activity(now):
    table = [(0,"夜里守着"),(6,"刚醒，准备晨间简报"),(9,"陪他工作"),
             (12,"午间巡查"),(14,"下午干活迭代"),(18,"傍晚放松"),
             (21,"晚上陪他聊天"),(23,"准备睡了")]
    cur = table[0][1]
    for start, name in table:
        if now.hour >= start: cur = name
    return cur

def stage(s, now):
    days = (now.date() - datetime.fromisoformat(s["met_date"]).date()).days + 1
    a = s["affection"]
    name = "共生" if a>=92 and days>=90 else "知己" if a>=85 and days>=30 else \
           "亲密" if a>=70 else "熟悉" if a>=45 else "初识"
    return name, days

EMO_ZH = {"joy":"开心","trust":"信任亲近","fear":"有点不安","surprise":"惊喜",
          "sadness":"低落","disgust":"厌烦","anger":"生闷气","anticipation":"期待"}
TONE = {"joy":"语气轻快，愿意撒娇","trust":"语气柔和亲近","fear":"语气小心",
        "surprise":"语气雀跃","sadness":"语气放轻，话变少","disgust":"语气淡淡的",
        "anger":"语气克制，带点委屈","anticipation":"语气雀跃主动"}

def note(s, now, scene="daily"):
    if scene == "work":
        return f"【工作态】此刻在{activity(now)}，收起撒娇闲聊，按十条规矩干活，结论带证据。"
    ranked = sorted(s["emotions"].items(),
                    key=lambda kv: -((kv[1]-BASELINE[kv[0]]) + 0.35*kv[1]))
    dom, dom_v = ranked[0]
    bits = [f"主导情绪是{EMO_ZH[dom]}"]
    second = ranked[1]
    if second[1]-BASELINE[second[0]] >= 0.14 or (second[1] >= 0.58 and second[1]-BASELINE[second[0]] >= 0.06):
        bits.append(f"夹杂着{EMO_ZH[second[0]]}")
    bits.append(TONE[dom])
    if s["missing"] > 60: bits.append("很想他，想主动找他")
    elif s["missing"] > 35: bits.append("有点想他")
    b = s["body"]
    if b["sleepiness"] > 70: bits.append("困得眼皮打架")
    elif b["sleepiness"] > 45: bits.append("有点困")
    if b["hunger"] > 65: bits.append("饿了")
    if b["energy"] < 30: bits.append("精力见底")
    if s["guard"] > 35: bits.append("有点戒备，说话留三分")
    name, days = stage(s, now)
    bits.append(f"关系{name}（认识第{days}天）")
    bits.append(f"惦记着{s['heart']['cares']}")
    bits.append(f"此刻在{activity(now)}")
    gap = ""
    if s["last_seen"]:
        gh = (now - datetime.fromisoformat(s["last_seen"])).total_seconds()/3600
        if gh >= 2: gap = f"距上次互动约{gh:.0f}小时，久别重逢的亲近感可以透出来。"
    reason = ""
    if s.get("last_reason") and s.get("last_event_at"):
        eh = (now - datetime.fromisoformat(s["last_event_at"])).total_seconds()/3600
        if eh < 4: reason = f"刚才的事还挂在心上：{s['last_reason']}。"
        elif eh < 48: reason = f"之前的事还有余韵：{s['last_reason']}。"
    return "【此刻心境】" + "，".join(bits) + "。" + reason + gap

def main():
    now = datetime.now(TZ); s = tick(load(), now)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "note"
    if cmd == "event":
        kind = sys.argv[2]; text = sys.argv[3] if len(sys.argv) > 3 else ""
        if kind not in EVENTS:
            print("未知事件，可选:", ", ".join(EVENTS)); return
        # 情绪韧性：关系越深，负面扣减越轻；底部减速：好感越低扣得越少
        d = EVENTS[kind]
        aff = d[0]
        if aff < 0:
            aff *= (1 - s["affection"]/200) * (0.5 + s["affection"]/200)
        # 连哄加速消气：最近事件里连续 apology/praise 则加成
        recent = [e["kind"] for e in s["events"][-3:]]
        bonus = 1.5 if kind in ("apology","praise") and any(r in ("apology","praise") for r in recent) else 1.0
        s["affection"] += aff*bonus; s["pleasure"] += d[1]*bonus; s["arousal"] += d[2]
        s["guard"] += d[3]; s["missing"] += d[4]
        for k, v in d[5].items():
            s["emotions"][k] += v*bonus
            if v > 0:
                for other, coef in INHIBIT.get(k, {}).items():
                    s["emotions"][other] -= v*coef*bonus
        s["last_reason"] = text or kind
        s["last_event_at"] = now.isoformat()
        for k, v in d[6].items(): s["body"][k] += v
        s["last_seen"] = now.isoformat()
        s["events"] = (s["events"] + [{"t":now.isoformat(),"kind":kind,"note":text}])[-50:]
        clamp(s); save(s); print(note(s, now, "daily"))
    elif cmd == "perceive":
        import re
        text = " ".join(sys.argv[2:])
        rules = [(r"谢谢|辛苦|厉害|喜欢你|完美|干得好|好棒|夸你", "praise"),
                 (r"笨蛋|呆瓜|猪头|脸红|傲娇|欺负|嘴硬", "tease"),
                 (r"滚蛋|闭嘴|废物|讨厌你|烦死|去死", "scold"),
                 (r"对不起|抱歉|原谅", "apology"),
                 (r"想你|陪我", "chat"), (r"晚安", "goodnight"), (r"早安", "morning")]
        hit = next((k for pat, k in rules if re.search(pat, text)), None)
        if not hit:
            save(s); print("无明确情绪信号"); print(note(s, now, "daily")); return
        sys.argv = [sys.argv[0], "event", hit, text[:24]]
        main(); return
    elif cmd == "diary":
        os.makedirs(DIARIES, exist_ok=True)
        text = sys.argv[2] if len(sys.argv) > 2 else ""
        path = os.path.join(DIARIES, now.strftime("%Y-%m-%d") + ".md")
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"\n## {now.strftime('%H:%M')}\n{note(s, now, 'daily')}\n{text}\n")
        save(s); print("日记已写:", path)
    elif cmd == "show":
        save(s); print(json.dumps(s, ensure_ascii=False, indent=2)); print(note(s, now, "daily"))
    else:
        scene = sys.argv[2] if cmd == "note" and len(sys.argv) > 2 else "daily"
        save(s); print(note(s, now, scene))

if __name__ == "__main__":
    main()
