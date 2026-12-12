"""
نفس منطق مؤشر Pine (جدول جميل + ارتداد ترند) لكن على شموع فريم واحد.
كل فريم يُحسب على شموعه هو فقط، فالأسعار ثابتة ولا تتأثر بأي شيء آخر.
"""
from datetime import datetime, timezone


def run_strategy(t, o, h, l, c, use3=True):
    n = len(c)
    if n < 5:
        return {"active": False, "last_res": 0}

    # هايكن آشي يدوي
    ha_c = [(o[i] + h[i] + l[i] + c[i]) / 4 for i in range(n)]
    ha_o = [0.0] * n
    ha_o[0] = (o[0] + c[0]) / 2
    for i in range(1, n):
        ha_o[i] = (ha_o[i - 1] + ha_c[i - 1]) / 2

    yA = yB = yC = None
    direction = 0
    sig_n = 0
    last_sig = 0
    act = False
    a_dir = a_bar = 0
    a_e = a_t = a_s = None
    last_res = 0
    opened_at = None

    for i in range(2, n):
        p, pp = i - 1, i - 2
        is_short = ha_c[p] > ha_o[p] and (ha_c[p] - ha_c[pp]) < 0
        is_long = ha_c[p] < ha_o[p] and (ha_c[p] - ha_c[pp]) > 0

        if is_short or is_long:
            yC, yA = yA, yB
            yB = h[p] if is_short else l[p]
            direction = -1 if is_short else 1
            sig_n += 1

        # متابعة الصفقة النشطة (من الشمعة التي بعد الدخول)
        if act and i > a_bar:
            hit_tp = h[i] >= a_t if a_dir == 1 else l[i] <= a_t
            hit_sl = l[i] <= a_s if a_dir == 1 else h[i] >= a_s
            if hit_tp or hit_sl:
                last_res = 1 if (hit_tp and not hit_sl) else -1  # الاثنان معاً = خسارة
                act = False

        # فتح صفقة جديدة: خطة صالحة + إشارة جديدة
        if not act and direction != 0 and yA is not None and yB is not None and sig_n != last_sig:
            levels = [yA, yB]
            if use3 and yC is not None:
                levels.append(yC)
            up, lo = max(levels), min(levels)
            if lo < yB < up:
                act = True
                a_dir = direction
                a_bar = i
                a_e = yB
                a_t = lo if direction == -1 else up
                a_s = up if direction == -1 else lo
                last_sig = sig_n
                opened_at = t[i]

    out = {"active": act, "last_res": last_res, "price": c[-1]}
    if act:
        rr = abs(a_t - a_e) / abs(a_s - a_e) if a_s != a_e else None
        out.update({
            "dir": a_dir, "entry": a_e, "tp": a_t, "sl": a_s, "rr": rr,
            "opened_at": datetime.fromtimestamp(opened_at, tz=timezone.utc).isoformat() if opened_at else None,
        })
    return out
