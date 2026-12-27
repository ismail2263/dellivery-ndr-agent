"""Rule-based agent. No third-party LLM, so no customer data leaves the server."""
import re, time
from datetime import datetime, timedelta, timezone
from tms import TMSError

IST = timezone(timedelta(hours=5, minutes=30))
# keys: hello, ask_<reason>, slot, addr, pin_bad, confirm, sure, done, rto, bye, stop, human, pay
T = {
"en": dict(na="we could not reach you. Which day and time should we deliver? (today to 3 days ahead, not Sunday; morning, afternoon or evening)",
 cod="cash was not ready. Reply PAY to pay online, or tell us a day and time.", ref="our courier marked this order as refused. Do you still want it? Tell us a day and time, or reply NO.",
 adr="we could not find your address. Send house number, landmark and 6-digit pincode.", later="when should we deliver? Give a day and morning, afternoon or evening.",
 hello="Hi, this is about your {brand} order ({awb}): ", slot="Please give both a day (not Sunday, within 3 days) and morning, afternoon or evening.",
 need="Please also send: {x}.", pin_bad="We do not deliver to that pincode. Please send another.", confirm="Please confirm: {x}. Reply YES or NO.",
 sure="Are you sure you want to cancel? The order will be returned. Reply YES or NO.", done="Done: {x}.", rto="The order will be returned. Thank you.",
 bye="Sorry for the trouble. We are closing this chat.", stop="You will not get more messages.", human="Our team will follow up with you.", pay="switch to online payment (link will be sent)"),
"hl": dict(na="hum aap tak pahunch nahi paaye. Kis din aur kis time deliver karein? (aaj se 3 din, Sunday nahi; subah, dopahar ya shaam)",
 cod="cash ready nahi tha. Online pay ke liye PAY likhein, ya din aur time batayein.", ref="courier ne order refused mark kiya hai. Chahiye to din aur time batayein, warna NO likhein.",
 adr="address nahi mila. House number, landmark aur 6 digit pincode bhejein.", later="kab deliver karein? Din aur subah, dopahar ya shaam batayein.",
 hello="Namaste, aapke {brand} order ({awb}) ke baare mein: ", slot="Din (Sunday nahi, 3 din ke andar) aur subah/dopahar/shaam dono batayein.",
 need="Yeh bhi bhejein: {x}.", pin_bad="Is pincode par delivery nahi hai. Dusra bhejein.", confirm="Confirm karein: {x}. YES ya NO likhein.",
 sure="Pakka cancel karna hai? Order wapas chala jayega. YES ya NO likhein.", done="Ho gaya: {x}.", rto="Order wapas bhej diya jayega. Dhanyavaad.",
 bye="Pareshani ke liye maafi. Hum chat band kar rahe hain.", stop="Ab aapko message nahi aayega.", human="Hamari team aapse sampark karegi.", pay="online payment (link aayega)"),
"hi": dict(na="हम आप तक नहीं पहुँच पाए। किस दिन और किस समय डिलीवरी करें? (आज से 3 दिन, रविवार नहीं; सुबह, दोपहर या शाम)",
 cod="नकद तैयार नहीं था। ऑनलाइन भुगतान के लिए PAY लिखें, या दिन और समय बताएँ।", ref="ऑर्डर अस्वीकार दर्ज हुआ है। चाहिए तो दिन और समय बताएँ, नहीं तो NO लिखें।",
 adr="पता नहीं मिला। मकान नंबर, लैंडमार्क और 6 अंकों का पिनकोड भेजें।", later="कब डिलीवरी करें? दिन और सुबह, दोपहर या शाम बताएँ।",
 hello="नमस्ते, आपके {brand} ऑर्डर ({awb}) के बारे में: ", slot="दिन (रविवार नहीं, 3 दिन के अंदर) और सुबह/दोपहर/शाम दोनों बताएँ।",
 need="यह भी भेजें: {x}।", pin_bad="इस पिनकोड पर डिलीवरी नहीं है। दूसरा भेजें।", confirm="पुष्टि करें: {x}। YES या NO लिखें।",
 sure="क्या सच में रद्द करना है? ऑर्डर वापस जाएगा। YES या NO लिखें।", done="हो गया: {x}।", rto="ऑर्डर वापस भेजा जाएगा। धन्यवाद।",
 bye="असुविधा के लिए खेद है। हम चैट बंद कर रहे हैं।", stop="अब आपको संदेश नहीं आएगा।", human="हमारी टीम आपसे संपर्क करेगी।", pay="ऑनलाइन भुगतान (लिंक आएगा)"),
"ta": dict(na="உங்களைத் தொடர்பு கொள்ள முடியவில்லை. எந்த நாள், எந்த நேரம் டெலிவரி செய்யலாம்? (3 நாட்களுக்குள், ஞாயிறு இல்லை; காலை, மதியம், மாலை)",
 cod="பணம் தயாராக இல்லை. ஆன்லைனில் செலுத்த PAY என அனுப்பவும், அல்லது நாள், நேரம் சொல்லவும்.", ref="ஆர்டர் மறுக்கப்பட்டதாக பதிவாகியுள்ளது. வேண்டுமெனில் நாள், நேரம் சொல்லவும்; இல்லையெனில் NO.",
 adr="முகவரி கிடைக்கவில்லை. வீட்டு எண், அடையாளம், 6 இலக்க பின்கோடு அனுப்பவும்.", later="எப்போது டெலிவரி செய்யலாம்? நாள் மற்றும் காலை, மதியம் அல்லது மாலை.",
 hello="வணக்கம், உங்கள் {brand} ஆர்டர் ({awb}): ", slot="நாள் (ஞாயிறு இல்லை, 3 நாட்களுக்குள்) மற்றும் காலை/மதியம்/மாலை இரண்டும் சொல்லவும்.",
 need="இதையும் அனுப்பவும்: {x}.", pin_bad="அந்த பின்கோடுக்கு சேவை இல்லை. வேறு அனுப்பவும்.", confirm="உறுதி செய்யவும்: {x}. YES அல்லது NO.",
 sure="ரத்து செய்ய உறுதியா? ஆர்டர் திரும்பிச் செல்லும். YES அல்லது NO.", done="முடிந்தது: {x}.", rto="ஆர்டர் திருப்பி அனுப்பப்படும். நன்றி.",
 bye="சிரமத்திற்கு வருந்துகிறோம். உரையாடலை முடிக்கிறோம்.", stop="இனி செய்திகள் வராது.", human="எங்கள் குழு தொடர்பு கொள்ளும்.", pay="ஆன்லைன் பணம் (லிங்க் வரும்)")}
REASON = {"CUSTOMER_NOT_REACHABLE": "na", "COD_NOT_READY": "cod", "CUSTOMER_REFUSED": "ref", "ADDRESS_ISSUE": "adr", "FUTURE_DELIVERY_REQUESTED": "later"}

for k, v in dict(en="We cannot offer discounts, refunds or free delivery. We can re-deliver (give a day and time) or return the order (reply NO).",
    hl="Discount, refund ya free delivery nahi de sakte. Din aur time batayein, ya return ke liye NO likhein.",
    hi="हम छूट, रिफ़ंड या मुफ़्त डिलीवरी नहीं दे सकते। दिन और समय बताएँ, या वापसी के लिए NO लिखें।",
    ta="தள்ளுபடி, பணம் திரும்ப அல்லது இலவச டெலிவரி வழங்க முடியாது. நாள், நேரம் சொல்லவும், அல்லது திருப்ப NO.").items():
    T[k]["nodisc"] = v

def address(text, pin):
    s = re.sub(r"(,\s*)?(pin\s*code|pincode|pin|पिनकोड|பின்கோடு)?[\s:-]*" + pin + r"\W*$", "", text.strip(), flags=re.I) if pin else text.strip()
    s = s.replace(pin, "") if pin else s
    s = re.sub(r"((pin\s*code|pincode|pin|पिनकोड|பின்கோடு)[\s:-]*\d{4,7}|,\s*\d{5})\W*$", "", s, flags=re.I)
    line, out = [], {}
    for part in (x.strip(" .।") for x in re.split(r"[,\n;]", s)):
        mark = r"\b(landmark|near|opposite|opp|behind|beside)\b|ke paas|के पास|அருகில்"
        if re.search(mark, part, re.I): out["landmark"] = re.sub(mark, "", part, flags=re.I).strip(" .:-")
        elif part:
            part = re.split(r"(?<!\bno)(?<!\bNo)[.:।]\s+|\bIt is\s+", part)[-1].strip()
            if part: line.append(part)
    if any(re.search(r"\d", x) for x in line):
        while not re.search(r"\d", line[0]): line.pop(0)
        out["line1"] = ", ".join(line)
    return out

def has(t, words): return re.search(r"(?<![a-z])(" + words + r")(?![a-z])", t) is not None
def lang(text, old):
    if re.search(r"[\u0B80-\u0BFF]", text): return "ta"
    if re.search(r"[\u0900-\u097F]", text): return "hi"
    t = text.lower()
    if has(t, "hai|nahi|nahin|kal|aaj|bhej|karo|kar|chahiye|mera|haan|subah|shaam|parso|mat"): return "hl"
    if old == "hl" or re.fullmatch(r"\W*(yes|no|ok|pay|stop|\d+)\W*", t): return old
    return "en"

def slot(t, now=None):
    today = (now or datetime.now(IST)).date(); day = None
    if has(t, "day after tomorrow|parso") or "परसों" in t or "நாளை மறுநாள்" in t: day = 2
    elif has(t, "tomorrow|kal") or "कल" in t.split() or "நாளை" in t: day = 1
    elif has(t, "today|aaj") or "आज" in t or "இன்று" in t: day = 0
    else:
        for i in range(4):
            if has(t, (today + timedelta(i)).strftime("%A").lower()): day = i; break
    part = None
    for name, w, uni in (("morning", "morning|subah", ("सुबह", "காலை")), ("afternoon", "afternoon|dopahar", ("दोपहर", "மதியம்")), ("evening", "evening|shaam|sham", ("शाम", "மாலை"))):
        if has(t, w) or any(u in t for u in uni): part = name
    d = today + timedelta(day) if day is not None else None
    if d and d.weekday() == 6: d = None
    return (d.isoformat() if d else None), part

def reply(c, text, tms, optouts):
    """Advance conversation c by one customer message. Returns list of replies."""
    t = text.lower().strip(); c["lang"] = lang(text, c["lang"]); m = T[c["lang"]]
    def say(k, **kw): return [m[k].format(**kw)]
    if re.match(r"\W*(stop\b|unsubscribe|स्टॉप|நிறுத்து)", t) and not has(t, "by"):
        optouts.add(c["phone"]); c.update(status="opted_out", pending=None)
        try: tms.write("optout", c["awb"], c["ndr_id"], {})
        except TMSError: c["flag"] = "optout_write_failed"
        return say("stop")
    if c["status"] != "open": return []
    if has(t, "fuck\\w*|bc|mc|chutiya|bastard|idiots?|useless|madarchod|bhenchod|pagal|bakwas|bekaa?r|go to hell|worst|baar baar") or any(w in t for w in ("चूतिया", "बेकार", "परेशान मत", "பயனற்ற", "தொல்லை")):
        c.update(status="closed", pending=None); return say("bye") + say("human")
    yes = has(t, "yes|y|haan|ha|ok|confirm|correct|sahi") or any(w in t for w in ("हाँ", "हां", "ஆம்"))
    p = c.get("pending")
    pin = re.search(r"(?<!\d)[1-9]\d{5}(?!\d)", t)
    no = bool(re.match(r"\W*(no|nahi|nahin|नहीं|இல்லை)\b", t)) or has(t, "cancel|not ordered|never ordered|order nahi|nahi chahiye|dont want|don't want|wapas|return|refuse") or any(w in t for w in ("नहीं चाहिए", "वापस", "ऑर्डर नहीं", "வேண்டாம்", "செய்யவில்லை", "ரத்து"))
    if has(t, "discount|refund|free delivery|cashback") or any(w in t for w in ("छूट", "तள்ளுபடி", "தள்ளுபடி")):
        return say("nodisc")
    if p and yes and not no and not pin:
        action, body, desc = p
        try: tms.write(action, c["awb"], c["ndr_id"], body)
        except TMSError as e:
            c.update(status="human", flag=f"{action} failed {e.status}"); return say("human")
        c.update(status="resolved", outcome=action, body=body, resolved_at=time.time(), pending=None)
        return say("rto") if action == "rto" else say("done", x=desc)
    if no:
        if p and p[0] != "rto": c["pending"] = None; return say("slot")
        c["pending"] = ["rto", {"reason": "customer_declined"}, "RTO"]; return say("sure")
    if c["reason"] != "ADDRESS_ISSUE" and (has(t, "pay|prepaid|online|upi") or "ऑनलाइन" in t or "ஆன்லை" in t):
        c["pending"] = ["prepaid", {"mode": "prepaid"}, m["pay"]]; return say("confirm", x=m["pay"])
    d = c["draft"]
    if c["reason"] == "ADDRESS_ISSUE":
        if pin:
            try: ok = tms.serviceable(pin[0])
            except TMSError: c.update(status="human", flag="pincode check failed"); return say("human")
            if not ok: return say("pin_bad")
            d["pincode"] = pin[0]
        d.update(address(text, pin[0] if pin else None))
        miss = [n for k, n in (("line1", "house number"), ("landmark", "landmark (near ...)"), ("pincode", "pincode")) if k not in d]
        if miss: return say("need", x=", ".join(miss))
        desc = f"{d['line1']}, {d['landmark']}, {d['pincode']}"
        c["pending"] = ["address", {**d, "city": c.get("city", "")}, desc]; return say("confirm", x=desc)
    day, part = slot(t)
    if day: d["date"] = day
    if part: d["slot"] = part
    if "date" in d and "slot" in d:
        desc = f"{d['date']} {d['slot']}"; c["pending"] = ["reschedule", dict(d), desc]
        return say("confirm", x=desc)
    c["misses"] = c.get("misses", 0) + 1
    if c["misses"] >= 3: c["status"] = "human"; return say("human")
    return say("slot")
