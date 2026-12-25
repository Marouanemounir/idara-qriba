"""Stateless dialogue. The client keeps the small context; the server stores and logs nothing."""
import re

from .catalogue import Catalogue, tokens
from .data import Store
from .llm import understand as llm_understand
from .service import NotFound, cost_for
from .understand import Matcher, key, language, norm

T = {
    "fr": {
        "aide": "Bonjour, je suis Idara Qriba. Dites-moi votre commune et votre démarche, par exemple « passeport à Rissani ». J'ai {n} fiches complètes. Les plus demandées : {liste}.\nJe ne garde aucun message. N'envoyez ni nom ni numéro de carte.\nPour les autres démarches, je cherche dans la liste officielle ({total} titres) : administration et lien, sans les pièces.",
        "inconnu": "Je ne sais pas. Je n'ai pas de fiche vérifiée pour cette demande, et je préfère ne pas inventer.\nJe connais : {liste}.",
        "commune": "{demarche} : dans quelle commune êtes-vous ?",
        "commune_inconnue": "Je ne reconnais pas cette commune. Pouvez-vous réécrire son nom ?",
        "demarche": "D'accord, {commune}. Pour quelle démarche ? Je connais : {liste}.",
        "choix_demarche": "Quelle démarche voulez-vous ?",
        "choix_commune": "De quelle commune parlez-vous ?",
        "confirmer": "Vous voulez dire {commune} ?",
        "hors_zone": "Je ne sais pas pour {commune} : je n'ai pas de trajet calculé pour cette commune.",
        "catalogue": "Je n'ai pas de fiche complète pour cette demande. Voici ce que j'ai trouvé dans la liste officielle. Laquelle voulez-vous ?",
        "trouve": "J'ai trouvé ces démarches dans la liste officielle. Laquelle voulez-vous ?",
        "organisme": "Cette démarche existe dans plusieurs administrations. Laquelle ?",
        "aucune": "D'accord. Essayez avec d'autres mots, ou cherchez sur le portail officiel : https://www.idarati.ma",
        "non": "D'accord. Quel est le nom de votre commune ?",
    },
    "ar": {
        "aide": "السلام، أنا إدارة قريبة. قول ليا الجماعة ديالك والوثيقة اللي بغيتي، مثلا « الباسبور فالريصاني ». عندي {n} فيشة كاملة. اللي كيتطلبو بزاف: {liste}.\nما كنسجل حتى رسالة. ما تصيفطش السمية ولا رقم البطاقة.\nبالنسبة للمساطر الأخرى، كنقلب فاللائحة الرسمية ({total} عنوان): الإدارة والرابط، بلا الوثائق.",
        "inconnu": "ما عرفتش. ما عنديش فيشة مؤكدة لهاد الطلب، وما بغيتش نخترع ليك.\nكنعرف: {liste}.",
        "commune": "{demarche}: فأينا جماعة ساكن؟",
        "commune_inconnue": "ما عرفتش هاد الجماعة. عاود كتب ليا سميتها عفاك.",
        "demarche": "مزيان، {commune}. شنو الوثيقة اللي بغيتي؟ كنعرف: {liste}.",
        "choix_demarche": "شنو الوثيقة اللي بغيتي؟",
        "choix_commune": "على أينا جماعة كتهضر؟",
        "confirmer": "واش قصدك {commune}؟",
        "hors_zone": "ما عرفتش بالنسبة ل {commune}: ما عنديش الطريق محسوبة لهاد الجماعة.",
        "catalogue": "ما عنديش فيشة كاملة لهاد الطلب. هادشي اللي لقيت فاللائحة الرسمية. أينا وحدة بغيتي؟",
        "trouve": "لقيت هاد المساطر فاللائحة الرسمية. أينا وحدة بغيتي؟",
        "organisme": "هاد المسطرة كاينة فبزاف ديال الإدارات. أينا وحدة؟",
        "aucune": "واخا. جرب بكلمات أخرى، ولا قلب فالبوابة الرسمية: https://www.idarati.ma",
        "non": "واخا. شنو سمية الجماعة ديالك؟",
    },
}
NONE_LABEL = {"fr": "Aucune de ces démarches", "ar": "حتى وحدة"}
# Read aloud instead of a long list of administrative titles
ORAL = {
    "choix": {"fr": "Je n'ai pas de fiche complète. J'ai trouvé des démarches proches dans la liste officielle. Répondez avec le numéro.",
              "ar": "ما عنديش فيشة كاملة. لقيت مساطر قريبة فاللائحة الرسمية. جاوبني بالرقم."},
    "trouve": {"fr": "J'ai trouvé des démarches proches. Répondez avec le numéro.", "ar": "لقيت مساطر قريبة. جاوبني بالرقم."},
    "partielle": {"fr": "J'ai écrit l'administration et le lien officiel. Je ne connais pas encore les pièces ni le coût total.",
                  "ar": "كتبت ليك الإدارة والرابط الرسمي. الوثائق والتكلفة مازال ما عرفتهمش."},
}
YES = {"oui", "ok", "yes", "ah", "iyeh", "ayeh", "wah", "نعم", "ايه", "اه", "واه", "اييه"}
NO = {"non", "no", "la", "لا"}
GREET = {"bonjour", "salut", "salam", "slm", "bonsoir", "hello", "aide", "help", "menu", "السلام", "سلام", "عليكم", "مرحبا", "alaykoum", "3alikom"}


def num(v, digits=0):
    return f"{v:,.{digits}f}".replace(",", " ").replace(".", ",")


def dh(v):
    return num(v, 0 if float(v).is_integer() or v >= 100 else 2)


def duration(m: float, lang: str) -> str:
    h, r = divmod(int(round(m)), 60)
    if lang == "ar":
        return f"{h} س و {r} د" if h and r else f"{h} س" if h else f"{r} دقيقة"
    return f"{h} h {r:02d}" if h else f"{r} min"


def by(r: dict, lang: str) -> str:
    """Means of transport behind the amount; nothing when the office is within walking distance."""
    if not r["cout"]["transport_aller_retour"]["valeur"]:
        return ""
    if r["guichet"]["localise"]["meme_ville"]:
        return ", en taxi" if lang == "fr" else " بالطاكسي"
    return f", en {r['transport']['nom']['fr']}" if lang == "fr" else f" ب{r['transport']['nom']['ar']}"


def dearer(r: dict, lang: str) -> str:
    """Money really paid (time excluded), then the other means of transport. Only for trips out of the commune."""
    loc, c, f = r["guichet"]["localise"], r["cout"], r["frais"]["valeur"]
    if not loc or loc["meme_ville"] or f is None:
        return ""
    cash = f + r["hypotheses"]["nb_deplacements"]["valeur"] * c["transport_aller_retour"]["valeur"]
    out = f"\n👛 Argent à sortir : {dh(cash)} DH (le reste est la valeur de votre temps)" if lang == "fr" else f"\n👛 الفلوس اللي غادي تخرج : {dh(cash)} DH (والباقي هو قيمة الوقت ديالك)"
    for o in r["transport"]["autres"].values():
        if o["valeur"] is not None:
            out += f"\n🚗 En {o['nom']['fr']} : {dh(o['valeur'])} DH" if lang == "fr" else f"\n🚗 ب{o['nom']['ar']} : {dh(o['valeur'])} DH"
    return out


def write(r: dict, lang: str) -> str:
    """Fill the template. Every number comes from the engine, with its label."""
    L, loc, t, c = [], r["guichet"]["localise"], r["trajet"], r["cout"]
    h = r["hypotheses"]
    n, total = h["nb_deplacements"]["valeur"], c["total"]["valeur"]
    fr = lang == "fr"
    L.append(f"*{r['demarche'][lang]}*, {r['commune']['nom_affiche'] if fr else r['commune']['nom_ar']}")
    if r["en_ligne"]:
        L.append(f"💻 {r['en_ligne'][lang]}\n{r['en_ligne']['url']}")
    L.append(f"📍 {'Guichet compétent' if fr else 'الإدارة المختصة'} : {r['guichet']['competent'][lang]}")
    if loc:
        name = loc["nom"] if fr else f"{loc['nom_type_ar']}، {loc['commune_ar']}"
        unchecked = (loc["a_confirmer"] or "").startswith("à confirmer")
        extra = "" if r["guichet"]["etiquette"] == "officiel" or unchecked else (" [hypothèse : à confirmer avant de partir]" if fr else " [فرضية: تأكد قبل ما تمشي]")
        if loc["a_confirmer"] and not extra:
            extra += f" [{loc['a_confirmer']}]" if fr else " [تأكد من العنوان قبل ما تمشي]"
        L.append(f"➡️ {name}{extra}")
        m, km = t["minutes_aller"]["valeur"], t["km_aller"]["valeur"]
        if loc["dans_la_commune"]:
            L.append("🚗 Dans votre commune. Depuis un douar éloigné, comptez plus." if fr else "🚗 فالجماعة ديالك. إلا كنتي فدوار بعيد، زيد الوقت.")
        else:
            L.append(f"🚗 {'Trajet' if fr else 'الطريق'} : {duration(m, lang)}, {num(km)} km {'aller, par la route [calculé]' if fr else 'ذهاب [محسوب]'}")
    else:
        if r["guichet"]["type"] == "commune":
            L.append("❓ C'est votre " + ("arrondissement" if r["commune"]["niveau"] == "arrondissement" else "commune") + ", mais l'adresse du bureau manque dans mes données." if fr else "❓ هي " + ("المقاطعة" if r["commune"]["niveau"] == "arrondissement" else "الجماعة") + " ديالك، ولكن العنوان ديال المكتب ما كاينش فالمعطيات ديالي.")
        else:
            L.append("❓ Je ne sais pas où il se trouve exactement : il manque dans mes données. Demandez à votre commune." if fr
                     else "❓ ما عرفتش فين كاين بالضبط: ما كاينش فالمعطيات ديالي. سول الجماعة ديالك.")
    if some := r["commune"]["arrondissements"]:
        L.append(f"🏙️ Pour un trajet plus juste, donnez aussi votre arrondissement, par exemple « {some[0]} »." if fr else "🏙️ باش تكون الطريق مضبوطة، قول ليا حتى المقاطعة ديالك.")
    f = r["frais"]
    fee = "indisponible" if f["valeur"] is None else f"{dh(f['valeur'])} DH"
    if f["valeur"] is None:  # the amount depends on the case: say what is official, never a made-up total
        L.append(f"🧾 Frais : montant variable [officiel], {f['detail']}" if fr else "🧾 الواجبات : كتبدل على حساب الحالة ولا الجماعة [رسمي]، سول قبل ما تخلص")
    else:
        L.append(f"🧾 {'Frais' if fr else 'الواجبات'} : {fee} [{'officiel' if fr else 'رسمي'}]" + (f", {f['detail']}" if fr else ""))
    if total is not None:
        tr, lo = c["transport_aller_retour"]["valeur"], c["temps_perdu_aller_retour"]["valeur"]
        if fr:
            L.append(f"💰 Coût total estimé : {dh(total)} DH{by(r, lang)}\n= {dh(f['valeur'])} de frais + {n:g} aller-retour x ({dh(tr)} de transport + {dh(lo)} de temps)"
                     f"\n[hypothèses : {n:g} déplacement(s), {dh(h['tarif_km_dh']['valeur'])} DH/km, {dh(h['valeur_heure_dh']['valeur'])} DH/h ; attente non comptée]" + dearer(r, lang))
        else:
            L.append(f"💰 التكلفة التقديرية : {dh(total)} DH{by(r, lang)}\n= {dh(f['valeur'])} واجبات + {n:g} ذهاب وإياب x ({dh(tr)} نقل + {dh(lo)} وقت)"
                     f"\n[فرضيات : {n:g} تنقل، {dh(h['tarif_km_dh']['valeur'])} DH/km، {dh(h['valeur_heure_dh']['valeur'])} DH/h]" + dearer(r, lang))
    elif f["valeur"] is None and c["transport_aller_retour"]["valeur"] is not None:
        access = n * (c["transport_aller_retour"]["valeur"] + c["temps_perdu_aller_retour"]["valeur"])
        L.append(f"💰 Coût des déplacements, hors frais : {dh(access)} DH{by(r, lang)} [estimation : {n:g} déplacement(s), {dh(h['tarif_km_dh']['valeur'])} DH/km, {dh(h['valeur_heure_dh']['valeur'])} DH/h]" if fr
                 else f"💰 تكلفة التنقل بلا الواجبات : {dh(access)} DH{by(r, lang)} [تقدير: {n:g} تنقل، {dh(h['tarif_km_dh']['valeur'])} DH/km]")
    else:
        L.append("💰 Coût total : indisponible" if fr else "💰 التكلفة الإجمالية : ما متوفراش")
    L.append(f"⏳ {'Délai' if fr else 'المدة'} : {r['delai'][lang]}")
    docs = r["pieces"][lang]
    if docs:
        L.append(("📄 Pièces à apporter :" if fr else "📄 الوثائق المطلوبة :") + "".join(f"\n• {d}" for d in docs))
    else:
        L.append("📄 Pièces : je ne sais pas, je n'ai pas trouvé de liste officielle." if fr else "📄 الوثائق : ما عرفتش، ما لقيتش لائحة رسمية.")
    if r["precision"]:
        L.append(f"ℹ️ {r['precision'][lang]}")
    d = "/".join(reversed(r["source"]["consulte_le"].split("-")))
    L.append(f"🔎 Source : {r['source']['nom']}, consultée le {d}\n{r['source']['url']}" if fr else f"🔎 المصدر : {r['source']['nom']}، {d}\n{r['source']['url']}")
    text = "\n\n".join(L)
    # Keep amounts and units together inside right-to-left text
    return text if fr else re.sub(r"\d[\d ,]*(?:DH/km|DH/h|DH|km)", lambda m: f"\u2066{m.group(0)}\u2069", text)


def brief(r: dict, lang: str) -> str:
    """Short text that goes with a spoken answer: labels, documents and source are kept, the detail of the cost is not."""
    fr, loc, total, f = lang == "fr", r["guichet"]["localise"], r["cout"]["total"]["valeur"], r["frais"]
    L = [f"*{r['demarche'][lang]}*, {r['commune']['nom_affiche'] if fr else r['commune']['nom_ar']}"]
    if loc:
        sure = r["guichet"]["etiquette"] == "officiel" and not loc["a_confirmer"]
        L.append("📍 " + (loc["nom"] if fr else f"{loc['nom_type_ar']}، {loc['commune_ar']}") + ("" if sure else " [à confirmer]" if fr else " [تأكد من العنوان]"))
        if not loc["dans_la_commune"]:
            m, km = r["trajet"]["minutes_aller"]["valeur"], r["trajet"]["km_aller"]["valeur"]
            L.append(f"🚗 {duration(m, lang)}, {num(km)} km " + ("aller [calculé]" if fr else "ذهاب [محسوب]"))
    else:
        L.append(f"❓ {r['guichet']['competent'][lang]} : " + ("adresse absente de mes données" if fr else "العنوان ما كاينش فالمعطيات ديالي"))
    fee = "indisponible" if f["valeur"] is None else f"{dh(f['valeur'])} DH"
    cost = ("indisponible" if fr else "ما متوفراش") if total is None else f"{dh(total)} DH " + (f"[estimation{by(r, lang)}]" if fr else f"[تقدير{by(r, lang)}]")
    if f["valeur"] is None:
        L.append(f"🧾 Frais variables [officiel] : {f['detail']}" if fr else "🧾 الواجبات كتبدل على حساب الحالة ولا الجماعة")
    else:
        L.append(f"💰 {cost}\n🧾 {'dont frais' if fr else 'الواجبات'} : {fee} [{'officiel' if fr else 'رسمي'}]")
    if r["en_ligne"]:
        L.append(f"💻 {r['en_ligne'][lang]}\n{r['en_ligne']['url']}")
    docs = r["pieces"][lang]
    L.append(("📄 Pièces :" if fr else "📄 الوثائق :") + "".join(f"\n• {d}" for d in docs) if docs
             else "📄 Pas de liste officielle trouvée." if fr else "📄 ما لقيتش لائحة رسمية ديال الوثائق.")
    if r["precision"]:
        L.append(f"ℹ️ {r['precision'][lang]}")
    d = "/".join(reversed(r["source"]["consulte_le"].split("-")))
    L.append(f"🔎 {r['source']['nom']}, {d}\n{r['source']['url']}")
    text = "\n".join(L)
    return text if fr else re.sub(r"\d[\d ,]*(?:DH|km)", lambda m: f"\u2066{m.group(0)}\u2069", text)


class Bot:
    def __init__(self, store: Store, llm=llm_understand):
        self.store, self.m, self.llm, self.cat = store, Matcher(store), llm, Catalogue(store)

    def _list(self, lang):
        return ("، " if lang == "ar" else ", ").join(s["nom"][lang] for s in (x if "court" not in x else {"nom": x["court"]} for x in self.store.main_sheets.values()))

    def _say(self, lang, tpl, kind, ctx, options=None, result=None, **kw):
        text = T[lang][tpl].format(liste=self._list(lang), total=num(len(self.cat.entries)), n=len(self.store.sheets), regions=", ".join(self.store.regions.values()), **kw)
        return {"type": kind, "texte": text, "langue": lang, "contexte": ctx, "options": [o["libelle"] for o in options or []], "resultat": result}

    def _name(self, code, lang):
        c = self.store.places[code]
        return c["nom_ar"] if lang == "ar" and c["nom_ar"] else c["nom_affiche"]

    def _label(self, code, lang):
        c = self.store.places[code]
        return self._name(code, lang) + ("" if c.get("parent") else f" ({c['province']})")

    def _near(self, code):
        """City of the conversation: "Zouagha" after "Fès" needs no question."""
        return (self.store.places[code].get("parent") or code) if code else None

    def _choose_commune(self, codes, pid, lang, confirm):
        opts = [{"commune": c, "libelle": self._label(c, lang)} for c in codes[:6]]
        ctx = {"demarche": pid, "commune": None, "choix": [o["commune"] for o in opts], "langue": lang}
        if confirm and len(opts) == 1:
            r = self._say(lang, "confirmer", "question", ctx, commune=self._label(codes[0], lang))
            r["options"] = ["Oui", "Non"] if lang == "fr" else ["نعم", "لا"]
            return r
        r = self._say(lang, "choix_commune", "question", ctx, opts)
        r["texte"] += "".join(f"\n{i}. {o['libelle']}" for i, o in enumerate(opts, 1))
        return r

    def _choose_procedure(self, pids, commune, lang):
        opts = [{"libelle": self.store.sheets[p]["nom"][lang]} for p in pids]
        r = self._say(lang, "choix_demarche", "question", {"demarche": None, "commune": commune, "choix_demarche": pids, "langue": lang}, opts)
        r["texte"] += "".join(f"\n{i}. {o['libelle']}" for i, o in enumerate(opts, 1))
        return r

    def _choose_official(self, ids, commune, lang, key="choix_catalogue"):
        """Titles (or administrations) of the official list: the user always chooses, nothing is guessed."""
        label = self._official_label(lang, key)
        full = key == "choix_catalogue" and any(self.cat.by_id[i][0]["fiche"] for i in ids)
        r = self._say(lang, "organisme" if key != "choix_catalogue" else "trouve" if full else "catalogue", "question",
                      {"demarche": None, "commune": commune, key: ids, "langue": lang}, [{"libelle": label(i)} for i in ids])
        r["options"].append(NONE_LABEL[lang])
        r["texte"] += "".join(f"\n{i}. {o}" for i, o in enumerate(r["options"], 1))
        return {**r, "oral": ORAL["trouve" if full else "choix"][lang]} if key == "choix_catalogue" else r

    def _official_label(self, lang, key):
        if key == "choix_organisme":
            return lambda i: self.cat.by_id[i][1]["administration"]
        return lambda i: self.cat.label(self.cat.by_id[i][0], lang)

    def _search_official(self, text, commune, lang) -> dict | None:
        if e := self.cat.exact(text):
            return self.answer(commune, e["fiche"], lang)
        found = self.cat.search(text)
        return self._choose_official([e["id"] for e in found], commune, lang) if found else None

    def _not_that_sheet(self, pid, text, code, lang) -> dict:
        """The words are close to one of our sheets, but the request is another one: official list, or 'je ne sais pas'."""
        where, exact, left = self.m.communes(norm(text), self._near(code))
        found = self._search_official(left if exact else text, where[0] if exact and len(where) == 1 else code, lang)
        if found:
            return found
        r = self._say(lang, "inconnu", "je_ne_sais_pas", {"demarche": None, "commune": code, "langue": lang})
        r["texte"] = T[lang]["inconnu"].split(".")[0] + ". " + self.store.sheets[pid]["exclure_message"][lang]
        return r

    def _official(self, pid, commune, lang, asked_where=False) -> dict:
        """Partial answer: only what the official list says."""
        e, _ = self.cat.by_id[pid]
        if e["fiche"]:
            return self.answer(commune, e["fiche"], lang)
        if len(e["ou"]) > 1 and not asked_where:
            return self._choose_official([o["id"] for o in e["ou"]], commune, lang, "choix_organisme")
        return {"type": "reponse_partielle", "texte": self.cat.write(pid, lang), "langue": lang, "contexte": {"demarche": None, "commune": commune, "langue": lang},
                "options": [], "resultat": None, "oral": ORAL["partielle"][lang]}

    def _clean(self, ctx) -> dict:
        """The context comes from the client: keep only known ids."""
        ctx = ctx if isinstance(ctx, dict) else {}
        sheets, com = self.store.sheets, self.store.places
        lst = lambda k, ref: [x for x in (ctx.get(k) or []) if isinstance(x, str) and x in ref][:20] if isinstance(ctx.get(k), list) else []
        one = lambda k, ref: ctx.get(k) if isinstance(ctx.get(k), str) and ctx.get(k) in ref else None
        return {"demarche": one("demarche", sheets), "commune": one("commune", com), "choix": lst("choix", com),
                "choix_demarche": lst("choix_demarche", sheets),
                "choix_catalogue": lst("choix_catalogue", self.cat.by_id), "choix_organisme": lst("choix_organisme", self.cat.by_id), "langue": one("langue", T)}

    def _pick(self, text, items, label):
        """Answer to a numbered question: '2', the exact label, or yes when there is one choice."""
        t = norm(text)
        if t.isdigit():
            return items[int(t) - 1] if 1 <= int(t) <= len(items) else None
        if len(items) == 1 and t in {norm(y) for y in YES}:
            return items[0]
        return next((i for i in items if norm(label(i)) == t), None)

    def reply(self, text: str, ctx=None) -> dict:
        ctx, text = self._clean(ctx), (text or "").strip()[:500]
        words = set(norm(text).split())
        short = norm(text).isdigit() or words <= {norm(w) for w in YES | NO}
        lang = (ctx["langue"] if short else None) or language(text)
        pid, code = ctx["demarche"], ctx["commune"]

        # 1. Answer to our own question
        if ctx["choix"]:
            com = self.store.places
            c = self._pick(text, ctx["choix"], lambda x: self._label(x, lang))
            if c:
                return self.answer(c, pid, lang)
            if words & {norm(w) for w in NO} and len(words) == 1:
                return self._say(lang, "non", "question", {"demarche": pid, "commune": None, "langue": lang})
        if ctx["choix_demarche"]:
            p = self._pick(text, ctx["choix_demarche"], lambda x: self.store.sheets[x]["nom"][lang])
            if p:
                return self.answer(code, p, lang)
        for k in ("choix_catalogue", "choix_organisme"):
            if ctx[k]:
                p = self._pick(text, ctx[k], self._official_label(lang, k))
                if p:
                    return self._official(p, code, lang, asked_where=k == "choix_organisme")
                if norm(text) in {norm(NONE_LABEL[lang]), str(len(ctx[k]) + 1)} | {norm(w) for w in NO}:
                    return self._say(lang, "aucune", "je_ne_sais_pas", {"demarche": None, "commune": code, "langue": lang})
        if not words or words <= {norm(g) for g in GREET}:
            return self._say(lang, "aide", "aide", {"demarche": None, "commune": code, "langue": lang})

        # An arrondissement without its city: understand the rest of the sentence, then ask which city
        if (d := self.m.district(norm(text), self._near(code))) and not d[1]:
            r = self.reply(d[2].replace("|", " "), {"demarche": pid, "langue": lang})
            if r["type"] == "je_ne_sais_pas" or (r["type"] == "question" and not r["contexte"]["demarche"]):
                return r
            return self._choose_commune(d[0], r["contexte"]["demarche"] or pid, lang, confirm=True)

        # 2. Local rules. A known wording first: « سيارة جديدة » also contains the name of a commune
        if known := self.cat.usual.get(frozenset(tokens(text))):
            return self.answer(code, known, lang)
        pids, rest = self.m.procedures(text)
        blocked = [p for p in pids if self.m.excluded(p, text)]
        if blocked:
            return self._not_that_sheet(blocked[0], text, code, lang)
        codes, exact, left = self.m.communes(rest, self._near(code))
        unexplained = self.m.leftover(left)
        # "cnss" alone is vague: "congé maternité cnss" is not our CNSS sheet
        if len(pids) == 1 and (known := self.store.sheets[pids[0]].get("mots_compatibles")) and (exact or not codes):
            if set(unexplained) - {norm(w) for w in known}:
                return self._not_that_sheet(pids[0], text, code, lang)

        # "permis de chasse" is not one of our "permis" sheets: an official title says it better
        if pids and unexplained:
            asked = self.m.communes(norm(text), self._near(code))[2] if exact else text  # without the commune
            where = codes[0] if exact and len(codes) == 1 else code
            if (e := self.cat.exact(asked)) and pids != [e["fiche"]]:
                return self.answer(where, e["fiche"], lang)
            better = self.cat.search(asked, tight_only=True)
            if better and not any(e["fiche"] in pids for e in better):
                return self._choose_official([e["id"] for e in better], where, lang)

        # 3. LLM only when no procedure was recognised and something remains to understand
        waiting_commune, guess = bool(pid) and not code, False
        if not pids and unexplained and (exact or not waiting_commune):
            d = self.llm(text, self.store.main_sheets)
            if d and d["demarche"] != "inconnue" and not self.m.excluded(d["demarche"], text):
                pids, guess = [d["demarche"]], not d.get("sur", True)
                unexplained = []
            if d and not exact and d["commune"]:
                # Trust the name only if the user really wrote it
                if key(d["commune"]) and key(d["commune"]) in key(text):
                    codes, exact, _ = self.m.communes(d["commune"])
            if not pids:
                found = self._search_official(left if exact else rest, codes[0] if exact and len(codes) == 1 else code, lang)
                if found:
                    return found
                return self._say(lang, "inconnu", "je_ne_sais_pas", {"demarche": None, "commune": None, "langue": lang})

        if len(pids) > 1 or guess:
            return self._choose_procedure(pids, codes[0] if exact and len(codes) == 1 else code, lang)
        said_procedure = bool(pids)
        pid = pids[0] if pids else pid
        if codes and (not exact or len(codes) > 1):
            return self._choose_commune(codes, pid, lang, confirm=not exact)
        if codes:
            return self.answer(codes[0], pid, lang)
        if code and said_procedure and not unexplained:
            return self.answer(code, pid, lang)  # "et le passeport ?" keeps the commune
        if pid and (said_procedure and not unexplained):
            return self._say(lang, "commune", "question", {"demarche": pid, "commune": None, "langue": lang}, demarche=self.store.sheets[pid]["nom"][lang])
        if pid:
            r = self._say(lang, "commune_inconnue", "je_ne_sais_pas", {"demarche": pid, "commune": None, "langue": lang})
            return r
        return self._say(lang, "inconnu", "je_ne_sais_pas", {"demarche": None, "commune": None, "langue": lang})

    def answer(self, code, pid, lang) -> dict:
        ctx = {"demarche": pid, "commune": code, "langue": lang}
        if not code:
            return self._say(lang, "commune", "question", ctx, demarche=self.store.sheets[pid]["nom"][lang])
        if not self.store.places[code]["couverte"]:
            return self._say(lang, "hors_zone", "je_ne_sais_pas", {**ctx, "commune": None}, commune=self._name(code, lang))
        if not pid:
            return self._say(lang, "demarche", "question", ctx, commune=self._name(code, lang))
        try:
            r = cost_for(self.store, code, pid)
        except NotFound:
            return self._say(lang, "inconnu", "je_ne_sais_pas", {**ctx, "demarche": None})
        return {"type": "reponse", "texte": write(r, lang), "langue": lang, "contexte": ctx, "options": [], "resultat": r}
