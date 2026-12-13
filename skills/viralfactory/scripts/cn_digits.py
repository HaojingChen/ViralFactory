#!/usr/bin/env python3
"""Spoken Chinese numerals as the digits a viewer expects in a subtitle, after common publishing habits:
years digit by digit (一九〇〇年 -> 1900年), quantities (三百六十五天 -> 365天, 一万两千七百多公里 -> 12700多公里,
三亿 -> 3亿, 一千多万 -> 1000多万), decimals (零点九九九 -> 0.999), percentages (百分之五十点七 -> 50.7%),
ordinals from ten (第二十三 -> 第23), months and dates (二月 -> 2月), units of measurement (五分钟 -> 5分钟),
both ends of a range (十五到三十分钟 -> 15到30分钟) and numbers in sums (一加一等于二 -> 1加1等于2, 九 x -> 9x).
Words stay words: a count or ordinal under ten with a measure word (一个, 两种, 三次, 第一), 一 as "one / the
whole" (一生, 一天到晚), idioms and fixed expressions (一些, 十分, 万一, 十全十美, 四年一闰), fractions (三分之一),
vague numbers (几十, 十几, 三五天, 七八十), lunar dates (正月十五) and anything quoted (“日啖荔枝三百颗”, 《三十六计》).
In one line one measure word keeps one form: 十个人里有九个 -> 10个人里有9个, 三艘船、九十来个人 -> 3艘船、90来个人.

  cn_digits.py FILE_OR_DIR ...   every line of these explainer.json files (a DIR: its explainer.json, or
                                 each */explainer.json under it) whose subtitle changes, before -> after;
                                 then the lines that keep numerals as words, [marked] (a lone 一 not listed)
  cn_digits.py --test            the self-check

In code: display(line) is the subtitle text; display(line, shot["show"]) shows the shot's own
{"<spoken>": "<display>"} pieces exactly as written first. display_pieces(line, pieces, show) shows the
subtitle pieces cut from the spoken line (so their timing stays by the spoken characters) with the whole
line around each; changes(line, show) gives the [(start, end, display)] spans of the spoken line. Each
takes digits=False for the `show` pieces alone (explainer.json "subtitles": {"digits": false}).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DIG = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
DIGITS = "零〇一二三四五六七八九"           # digit by digit (years, decimals): no 两
UNITS = {"十": 10, "百": 100, "千": 1000}
N = "零〇一二两三四五六七八九十百千万亿"
RUN = re.compile(f"[{N}]+")

# words a numeral is part of, where no other numeral touches them (十字路口 but 八十字, 二百五 but 二百五十三)
IDIOMS = """一五一十 十全十美 十拿九稳 十有八九 十万火急 十万八千里 十恶不赦 十面埋伏 十年树木 十里八乡 十里桃花 十里洋场
    十八般 十八罗汉 十二生肖 十二星座 十二时辰 十三经 十三陵 十一期间 十一假期 十一黄金周 十一长假 二十四节气 二十四史
    二十四孝 三十而立 四十不惑 五十知天命 六十耳顺 七十古稀 三十六计 七十二变 七十二行 三百六十行 四十二章经 一百零八将
    九九八十一 七七四十九 三七二十一 一千零一夜 五十步笑百步 十万个为什么 三十年河东 三十年河西 弱水三千 三千丈 三千尺
    八千里路 三十功名 四百年又闰 四百年再闰 一是一 二是二 一就是一 二就是二 一点一滴 二百五 十字 十足 三分钟热度
    七月流火 六月飞雪 十月怀胎 五月天 八月十五 上下五千年 十项全能 十年磨一剑 十年寒窗 十年如一日 十天半个月
    十年九不遇 十成 十个手指 三天两头 三年五载 一百个不愿意 一万个不愿意 一百个放心 十万大山 七上八下 三下五除二
    三番五次 四分五裂 三头六臂 三天打鱼 三个臭皮匠 三人行 说三道四 低三下四""".split()
PROTECT = re.compile("|".join(
    [r"“[^”]*”", r"「[^」]*」", r"『[^』]*』", r"《[^》]*》", r"‘[^’]*’", r'"[^"]*"']   # quoted: as written
    + [(rf"(?<![{N}])" if w[0] in N else "") + w + (rf"(?![{N}])" if w[-1] in N else "") for w in IDIOMS]
    + [rf"(?<![{N}])十分(?![钟之])", rf"(?<![{N}])万一"]      # 十分 (very) but 十分钟, 二十分; 万一 but 一万一千
    + [rf"(?:农历|阴历|正月|腊月|冬月|[{N}]+月(?=初))[{N}初廿月]*"]))   # lunar dates stay words: 正月十五, 五月初五

# what may follow a quantity that becomes digits: a unit or measure word (十分 / 十字 / 十成 are idioms above;
# 里 is left out: 十里桃花)
MEASURE = re.compile(
    r"平方|立方|公里|千米|厘米|毫米|微米|纳米|英里|英尺|海里|公斤|千克|毫克|微克|毫升|小时|分钟|秒钟|星期|礼拜|世纪|周年|"
    r"周岁|摄氏度|华氏度|百分点|左右|上下|以上|以下|以内|之多|出头|[个只支条张本位名人口头匹件次回遍趟场届期天日年月周时分"
    r"秒刻岁代米尺寸丈亩克斤两吨升度倍元块角颗粒片层楼座栋间家所部台辆架艘首篇句字页章节段行列道门项种类样批群对双副套组份"
    r"杯碗瓶罐包袋箱盒根棵株朵枝把顶幅封声步下圈轮局集季级号点码帧卷册身窟尊船成折处]")
END = re.compile(r"$|[\s，。！？；：、,.!?;:…—~～\-－–·/|｜()（）\[\]【】“”‘’「」『』《》\"'A-Za-z0-9%‰℃°]")
STOP = re.compile(r"$|[\s，。！？；：、,.!?;:…）)」』”’》|｜]")      # where a bare number in a sum ends
# a unit of measurement: from two up a count takes digits too (休息五分钟 -> 休息5分钟, as 25分钟 next to it);
# a measure word keeps a count under ten a word (三颗心脏, 两天, 近四倍)
SI = re.compile(r"分钟|秒钟|小时|公里|千米|厘米|毫米|微米|纳米|毫克|微克|千克|公斤|毫升|平方|立方|摄氏度|[米克吨升秒]")
LATIN_UNIT = re.compile(r" ?(?:[KMGTP]B|[KMG]Hz|mAh|kWh|km|kg|cm|mm|ml|nm|kW)(?![A-Za-z])")   # 一 TB -> 1 TB
MATH_BEFORE = ("等于", "乘以", "除以", "乘", "是")     # 等于一 / 两边都乘三 / 左边是一，
RANGE = ("到", "至", "～", "~", "—", "-", "－")
OPS = ("加", "减", "乘", "乘以", "除以", "等于", "加上", "减去")     # 一加一等于二 -> 1加1等于2
YI_WORDS = "定下样起些直边般切共旦致同向时会阵番律再手身心口齐概面路道贯连并如来则"   # 一定 一下 一样…: not 点一 of 1.1


def _int(s: str) -> int | None:
    """The value of numerals written with units (一万两千七百 = 12700, 三百五 = 350); None when they are not
    (digit by digit 二〇〇〇, an approximation 三五 / 七八十)."""
    for ch, mult in (("亿", 10 ** 8), ("万", 10 ** 4)):
        if ch in s:
            hi, _, lo = s.partition(ch)
            h = _int(hi) if hi else None
            if not h:
                return None
            if not lo:
                return h * mult
            if len(lo) == 1 and DIG.get(lo):                  # 一万二 = 12000
                return h * mult + DIG[lo] * mult // 10
            low = _int(lo)
            return None if low is None or low >= mult else h * mult + low
    val, num, last, zero = 0, None, 10 ** 4, False
    for ch in s:
        if ch in "零〇":
            if num is not None:
                return None
            zero = True
        elif ch in DIG:
            if num is not None:
                return None
            num = DIG[ch]
        else:
            u = UNITS[ch]
            if u >= last or (num is None and ch != "十"):
                return None
            val, num, last, zero = val + (1 if num is None else num) * u, None, u, False
    if num is not None:
        val += num * last // 10 if 100 <= last < 10 ** 4 and not zero else num
    return val


def _div(v: int, unit: int) -> str:
    q, r = divmod(v, unit)
    return f"{q}.{str(r).rjust(len(str(unit)) - 1, '0').rstrip('0')}" if r else str(q)


def _fmt(v: int) -> str:
    """Digits; a big round number keeps 万 or 亿 (5万, 14.3万, 3.5亿) but 12700 stays whole."""
    if v >= 10 ** 12 and v % 10 ** 10 == 0:
        return _div(v, 10 ** 12) + "万亿"
    if v >= 10 ** 8 and v % 10 ** 6 == 0:
        return _div(v, 10 ** 8) + "亿"
    if v >= 10 ** 4 and (v % 10 ** 4 == 0 or v >= 10 ** 5 and v % 10 ** 3 == 0):
        return _div(v, 10 ** 4) + "万"
    return str(v)


def _pieces(run: str, at: int):
    """Where the numbers are in a run of numeral characters: none in one that starts with 百千万亿 (千里, 百年,
    万物, 百八十); a 两 that is not 两百/两千/两万/两亿 (十两, 一两个) begins a new one."""
    i, n, skip = 0, len(run), run[0] in "百千万亿"
    while i < n and run[i] in "百千万亿":
        i += 1
    while i < n:
        j = i + 1
        while j < n and not (run[j] == "两" and run[j + 1: j + 2] not in ("百", "千", "万", "亿")):
            j += 1
        if not skip:
            yield at + i, at + j
        i, skip = j, False



def _mathy(w: str, s: int, k: int) -> int:
    """A bare number under ten in a sum: 2 a coefficient (九 x, 三D), 1 a term (等于一, 两边都乘三, 左边是一，
    和一之间, 最后一个一？), 0 a word."""
    if re.match(r" ?[A-Za-z](?![A-Za-z])", w[k:]):
        return 2
    if not (STOP.match(w, k) or w.startswith("之间", k)):
        return 0
    prev = w[s - 1: s]
    if any(w.endswith(op, 0, s) for op in MATH_BEFORE) or (prev == "个" and not w.startswith("之间", k)):
        return 1
    return 1 if prev in ("和", "与", "跟") and w.startswith("之间", k) else 0


def _token(w: str, s: int, e: int) -> dict:
    """One run of numerals at w[s:e]: the span to replace (a, b) and its display, or display None to keep it."""
    run, prev = w[s:e], w[s - 1: s]
    t = {"s": s, "e": e, "a": s, "b": e, "out": None, "v": None, "plain": False, "qty": False}
    digit_run = len(run) > 1 and all(c in DIGITS for c in run)
    v = None if digit_run or (run[0] in "零〇" and len(run) > 1) else _int(run)
    k, dec, unit, approx = e, "", "", ""
    if v is not None and w[k: k + 1] == "点" and prev != "第":          # 五十点七; not 一点一点, 两点三十分, 三点一刻
        f = k + 1
        while f < len(w) and w[f] in DIGITS:
            f += 1
        nxt = w[f: f + 1]
        if f > k + 1 and not (nxt and nxt in "点十百千刻分") and not (w[f - 1] == "一" and nxt and nxt in YI_WORDS):
            dec, k = "." + "".join(str(DIG[c]) for c in w[k + 1: f]), f
            if w[k: k + 1] in ("万", "亿"):
                unit, k = w[k], k + 1
    if v is not None and w[k: k + 1] in ("多", "余", "来"):            # 七百多个, 二十余年, 九十来个人, 一千多万
        j = k + 1 + (w[k] != "来" and w[k + 1: k + 2] in ("万", "亿"))
        if MEASURE.match(w, j) or (w[k] != "来" and END.match(w, j)):
            approx, k = w[k: j], j
    t["v"], t["b"] = v, k
    pct = "%" if w.endswith("百分之", 0, s) else ""
    if prev == "几" or prev == "数" and run[0] == "十" or w[e: e + 1] == "几" or \
            (w.endswith("分之", 0, s) and not pct) or w.startswith("分之", k):
        return t                                                         # 几十 十几 数十, 三分之一
    if digit_run:                                                        # 一九〇〇年; 五一, 九一八 stay
        if len(run) >= 3 and (w[e: e + 1] == "年" or re.match(f"[到至～~—－-][{DIGITS}]{{3,4}}年", w[e:])):
            t["a"] = max(s, e - 4)
            t["out"] = "".join(str(DIG[c]) for c in w[t["a"]: e])
        return t
    if v is None:                                                        # 三五天, 七八十种, 两三百
        return t
    if pct:
        t["a"], t["out"] = s - 3, f"{v}{dec}{pct}{approx}"
    elif prev == "第":
        if len(run) > 1 or v >= 10:
            t["out"] = f"{v}{approx}"
    elif dec:
        t["out"], t["qty"] = f"{v}{dec}{unit}{approx}", True
    elif len(run) == 1 and v < 10:
        m = _mathy(w, s, k)
        if m:
            t["out"], t["b"] = str(v), k + (m == 2 and w[k] == " ")
        elif run != "一" and SI.match(w, k) or LATIN_UNIT.match(w, k) or run not in "两零〇" and w[k: k + 1] == "月":
            t["out"], t["qty"] = str(v), w[k: k + 1] != "月"             # 5分钟, 0摄氏度, 1 TB; 2月 (not 两个月)
        else:
            t["plain"] = True
    elif approx or run[-1] in "万亿" or MEASURE.match(w, k) or (run != "十" and END.match(w, k)) or \
            _mathy(w, s, k) == 1 or any(w.startswith(op, k) for op in OPS):
        t["out"], t["qty"] = _fmt(v) + approx, True
    else:
        t["plain"] = True                                                # 十全十美, 七十二变: unless a range says so
    return t


def _scan(text: str) -> tuple[list[tuple[int, int, str]], list[tuple[int, int]]]:
    """([(start, end, display)], [(start, end)] numerals kept as words) of a spoken line."""
    w, kept = list(text), []
    for m in PROTECT.finditer(text):
        w[m.start(): m.end()] = "\0" * (m.end() - m.start())
        kept += [(m.start() + r.start(), m.start() + r.end()) for r in RUN.finditer(m.group())
                 if re.search(f"[{DIGITS}两十]", r.group())]
    w = "".join(w)
    toks = []
    for m in RUN.finditer(w):
        for s, e in _pieces(m.group(), m.start()):
            if not toks or s >= toks[-1]["b"]:        # not the 七 of 五十点七 or the 万 of 三点五万
                toks.append(_token(w, s, e))
    unit = lambda t: (MEASURE.match(w, t["b"]) or [None])[0]
    changed = True
    while changed:                                  # the other end of a range, the hour of a time, the pair in 和一之间
        changed = False
        for t1, t2 in zip(toks, toks[1:]):
            gap = w[t1["b"]: t2["a"]]
            pair = gap in RANGE or gap in OPS or gap in ("和", "与", "跟") and t2["out"] and w.startswith("之间", t2["b"])
            clock = gap == "点" and t1["plain"] and w[t2["b"]: t2["b"] + 1] == "分" and (t2["out"] or t2["plain"])
            day = gap == "月" and t1["out"] and w[t2["b"]: t2["b"] + 1] in ("日", "号")      # 3月5日, 10月1日
            power = gap == "的" and w.startswith("次方", t2["b"])                          # 2的10次方
            listed = gap.endswith("、") and len(gap) <= 5 and MEASURE.match(gap) and \
                MEASURE.match(w, t2["b"])                                   # 3艘船、90来个人: one list, one form
            for x, y in ((t1, t2), (t2, t1)):
                if x["plain"] and not x["out"] and ((pair or listed) and y["out"] or clock or power or day and x is t2):
                    x["out"], x["qty"], changed = (_fmt(x["v"]) if x["v"] >= 10 else str(x["v"])), y["qty"], True
        # one measure word, one form in a line: 十个人里有九个 -> 10个人里有9个 (a lone 一 stays: 10个人里有一个)
        have = {unit(t) for t in toks if t["qty"]} - {None}
        for t in toks:
            if t["plain"] and not t["out"] and t["v"] not in (0, 1) and unit(t) in have:
                t["out"], t["qty"], changed = str(t["v"]), True, True
    for m in re.finditer("百分之百", w):
        toks.append({"a": m.start(), "b": m.end(), "out": "100%", "s": m.start(), "e": m.end()})
    out = sorted((t["a"], t["b"], t["out"]) for t in toks if t["out"])
    kept += [(t["s"], t["e"]) for t in toks if not t["out"]]
    return out, sorted(kept)


def changes(text: str, show: dict | None = None, digits: bool = True) -> list[tuple[int, int, str]]:
    """The spans of a spoken line its subtitle shows otherwise, [(start, end, display)] in order: the shot's own
    `show` pieces exactly as written (longest first), then the numerals around them (digits=False: only `show`)."""
    fixed = []
    for said, shown in sorted((show or {}).items(), key=lambda x: -len(x[0])):
        for m in re.finditer(re.escape(said), text) if said else ():
            if all(m.end() <= a or m.start() >= b for a, b, _ in fixed):
                fixed.append((m.start(), m.end(), str(shown)))
    return sorted(fixed + [c for c in (_scan(text)[0] if digits else []) if all(c[1] <= a or c[0] >= b for a, b, _ in fixed)])


def display(text: str, show: dict | None = None, digits: bool = True) -> str:
    """A spoken line as its subtitle shows it: numerals as digits where a reader expects them (see the top)."""
    out, at = [], 0
    for a, b, s in changes(text, show, digits):
        out += [text[at:a], s]
        at = b
    return "".join(out) + text[at:]


def display_pieces(line: str, pieces: list[str], show: dict | None = None, digits: bool = True) -> list[str]:
    """Subtitle pieces cut in order from a spoken line, as shown, each read with the whole line around it (so a
    list or a range across two pieces keeps one form). A piece not found in the line as it is, or one that
    cuts a number in two, is shown by itself."""
    ch, out, at = changes(line, show, digits), [], 0
    for p in pieces:
        i = line.find(p, at)
        if i < 0 or any(a < i < b or a < i + len(p) < b for a, b, _ in ch):
            out.append(display(p, show, digits))
            continue
        q, k, at = [], i, i + len(p)
        for a, b, s in ch:
            if i <= a and b <= at:
                q += [line[k:a], s]
                k = b
        out.append("".join(q) + line[k:at])
    return out


def marked(text: str, show: dict | None = None) -> str | None:
    """The subtitle with the numerals it keeps as words [marked]; None when it keeps none but a lone 一."""
    ch = changes(text, show)
    kept = [(a, b, f"[{text[a:b]}]") for a, b in _scan(text)[1]
            if text[a:b] != "一" and all(b <= x or a >= y for x, y, _ in ch)]
    if not kept:
        return None
    out, at = [], 0
    for a, b, s in sorted(ch + kept):
        out += [text[at:a], s]
        at = b
    return "".join(out) + text[at:]


def lines(doc: dict):
    """(where, line, show) for each line of an explainer.json: the shots' and their items'."""
    for s in doc.get("shots") or []:
        sid, show = s.get("id", "?"), s.get("show") if isinstance(s.get("show"), dict) else None
        if isinstance(s.get("line"), str) and s["line"].strip():
            yield sid, s["line"], show
        for n, it in enumerate(s.get("items") or [], 1):
            if isinstance(it, dict) and isinstance(it.get("line"), str) and it["line"].strip():
                yield f"{sid}.{n}", it["line"], show


TESTS = [
    # years, digit by digit; a range of years
    ("所以二〇〇〇年是闰年，一九〇〇年却不是。", "所以2000年是闰年，1900年却不是。"),
    ("从一四〇五年到一四三三年，郑和七次远航", "从1405年到1433年，郑和七次远航"),
    ("据碑文记载，公元三六六年，僧人乐僔", "据碑文记载，公元366年，僧人乐僔"),
    ("二〇一二年，一个叫 AlexNet 的模型", "2012年，一个叫 AlexNet 的模型"),
    ("唯一一九〇〇年，一九一四—一九一八年", "唯一1900年，1914—1918年"),
    ("五一假期，九一八事变", "五一假期，九一八事变"),
    # quantities with units or measure words; 万 / 亿 for big round numbers
    ("一年三百六十五天，才二十三个人？", "一年365天，才23个人？"),
    ("赤道直径一万两千七百多公里。", "赤道直径12700多公里。"),
    ("直径十四万三千公里，十二万多公里，四万九千五百公里", "直径14.3万公里，12万多公里，49500公里"),
    ("章鱼大约有五亿个神经元，号称八十万大军", "章鱼大约有5亿个神经元，号称80万大军"),
    ("三亿人，一千多万人，三亿五千万年", "3亿人，1000多万人，3.5亿年"),
    ("里面封存着五万多件古代文书", "里面封存着5万多件古代文书"),
    ("六百多年前，两千多年前，九十来个人，二十余年", "600多年前，2000多年前，90来个人，20余年"),
    ("给我十秒钟，十倍的 x，十个月", "给我10秒钟，10倍的 x，10个月"),
    ("地球二十四小时转一圈，往东每走十五度", "地球24小时转一圈，往东每走15度"),
    ("就是中午十二点。十点二十", "就是中午12点。10点20"),
    ("最大的版本有一百七十七乘一百七十七个格子", "最大的版本有177乘177个格子"),
    ("上世纪八十年代末", "上世纪80年代末"),
    ("此后一千年，按每一百克算", "此后1000年，按每100克算"),
    ("一万二，三百五，一百零五人，一千零八十", "12000，350，105人，1080"),
    ("十两银子", "10两银子"),
    ("二两酒", "二两酒"),
    # decimals, percentages
    ("百分之五十点七！超过一半。", "50.7%！超过一半。"),
    ("通常不到百分之十八，已经是百分之九十七", "通常不到18%，已经是97%"),
    ("百分之百，千分之三", "100%，千分之三"),
    ("零点九九九，零点三三三循环，九点九循环", "0.999，0.333循环，9.9循环"),
    ("只有四点六毫克，大约是三点九", "只有4.6毫克，大约是3.9"),
    ("一点五倍，三点五万人，三点二秒", "1.5倍，3.5万人，3.2秒"),
    ("一加一等于二，三乘以四等于十二", "1加1等于2，3乘以4等于12"),
    # ordinals; ranges
    ("一直乘到第二十三个人，第二十多名", "一直乘到第23个人，第20多名"),
    ("第一名，第五名，第三个寒食节，天下第三行书，排第几", "第一名，第五名，第三个寒食节，天下第三行书，排第几"),
    ("就长休息十五到三十分钟", "就长休息15到30分钟"),
    ("三到五个", "三到五个"),
    ("三到十五个", "3到15个"),
    ("两点三十分", "2点30分"),
    ("三点半，三点一刻", "三点半，三点一刻"),
    # sums
    ("两边都乘三，左边是一，右边是零点九循环。", "两边都乘3，左边是1，右边是0.9循环。"),
    ("两式一减，九 x 等于九。", "两式一减，9x 等于9。"),
    ("零点九循环和一之间，一个也塞不进", "0.9循环和1之间，一个也塞不进"),
    ("是零点零零零……最后一个一？", "是0.000……最后一个1？"),
    ("黑是一，白是零，信息就写在这里。", "黑是1，白是0，信息就写在这里。"),
    ("一半，加一半的一半……一直加下去，正好是一。", "一半，加一半的一半……一直加下去，正好是1。"),
    # words that stay words
    ("一些，一起，一样，一下，一边，一直，十分，万一，一模一样，三心二意，一举两得", None),
    ("一个，两种，三次，三颗心脏，两个多小时，四年一闰，一生，一天到晚，一点点，一点一点", None),
    ("三分之一，三分之二，二十分之一，万分之一", None),
    ("几千个，几十年，十几万，二十几岁，数十年，好几个月，成千上万张显卡，上千人", None),
    ("三五天，七八十种，两三百人，十七八岁，二三十年代，百八十块，十一二岁", None),
    ("人数二十三，数十年", "人数23，数十年"),
    ("十全十美，十字路口，差了十万八千里，三十而立，七十二变，十二生肖，二十四节气，一千零一夜", None),
    ("七上八下，跳了二十下；三番五次，试了二十次", "七上八下，跳了20下；三番五次，试了20次"),
    ("他却写下|“日啖荔枝三百颗”。《三十六计》", None),
    ("整百年不闰，四百年又闰。", None),
    ("你每天扫的二维码，千里江山图，百年老店，二百五", None),
    ("可零有无限多个，十一长假，一是一，二是二", None),
    ("一面一千六百多米长的崖壁上", "一面1600多米长的崖壁上"),
    ("八十字，十分钟，二十分", "80字，10分钟，20分"),
    ("正月十五，五月初五，农历八月十五，腊月二十三", None),
    # months and dates, units of measurement, one form per measure word in a line
    ("一年十二个月，凭什么只有二月这么短？", "一年12个月，凭什么只有2月这么短？"),
    ("补上了一月和二月，一九四九年十月一日，三月五号，两个月", "补上了1月和2月，1949年10月1日，3月5号，两个月"),
    ("然后休息五分钟；每做完四个番茄钟，就长休息十五到三十分钟。", "然后休息5分钟；每做完四个番茄钟，就长休息15到30分钟。"),
    ("一天两小时，零摄氏度，一 TB 硬盘，三D打印，一分钟看懂", "一天2小时，0摄氏度，1 TB 硬盘，3D打印，一分钟看懂"),
    ("这道题，十个人里有九个会做错，每十个人中就有一个", "这道题，10个人里有9个会做错，每10个人中就有一个"),
    ("只有三艘船、九十来个人。", "只有3艘船、90来个人。"),
    ("二十三个人里，有两人同一天生日？", "23个人里，有两人同一天生日？"),
    ("人体大约有三十七万亿个细胞，二的十次方", "人体大约有37万亿个细胞，2的10次方"),
]
SHOW_TESTS = [     # a shot's own pieces, as written
    ("规则是：四百年又闰", {"四百年又闰": "400年又闰"}, "规则是：400年又闰"),
    ("三分之一，写成小数", {"三分之一": "1/3"}, "1/3，写成小数"),
    ("一九〇〇年却不是", {"一九〇〇年": "一九〇〇年"}, "一九〇〇年却不是"),
]


def selftest() -> int:
    cases = [(said, display(said), said if want is None else want) for said, want in TESTS]
    cases += [(f"{said} {show}", display(said, show), want) for said, show, want in SHOW_TESTS]
    pieces = ["只有三艘船、", "九十来个人。", "从一四〇五年"]          # cut apart, read as one line
    cases.append((" | ".join(pieces), " | ".join(display_pieces("".join(pieces), pieces)), "只有3艘船、 | 90来个人。 | 从1405年"))
    bad = [c for c in cases if c[1] != c[2]]
    for said, got, want in bad:
        print(f"FAIL {said}\n  got  {got}\n  want {want}")
    print(f"{len(cases) - len(bad)}/{len(cases)} ok")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--test" in args:
        return selftest()
    files = []
    for a in args:
        p = Path(a)
        if not p.exists():
            sys.exit(f"error: {p} not found")
        files += ([p / "explainer.json"] if (p / "explainer.json").is_file() else sorted(p.glob("*/explainer.json"))) \
            if p.is_dir() else [p]
    n_changed = n_kept = 0
    for f in files:
        doc = json.loads(f.read_text(encoding="utf-8"))
        rows = list(lines(doc))
        off = isinstance(doc.get("subtitles"), dict) and doc["subtitles"].get("digits") is False
        changed = [(w, ln, display(ln, show, not off)) for w, ln, show in rows if display(ln, show, not off) != ln]
        kept = [] if off else [(w, m) for w, ln, show in rows if (m := marked(ln, show))]
        print(f"== {f}" + ("   (subtitles.digits is false: its subtitles stay as spoken, but for each shot's `show`)" if off else ""))
        for w, before, after in changed:
            print(f"  {w}  {before}\n    -> {after}")
        if kept:
            print("  kept as words:")
            for w, m in kept:
                print(f"  {w}  {m}")
        n_changed, n_kept = n_changed + len(changed), n_kept + len(kept)
    print(f"{len(files)} files: {n_changed} lines change, {n_kept} keep numerals as words")
    return 0


if __name__ == "__main__":
    sys.exit(main())
