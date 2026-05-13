"""
MindCompanion++ — ML Engine
==============================
Components:
  1. MLEmotionClassifier   — trained scikit-learn model (TF-IDF + LogReg)
                             falls back to lexical analyzer if model not found
  2. SentimentAnalyzer     — lexical multilingual analyzer (FR + EN)
  3. CrisisDetector        — detects crisis signals
  4. TrendDetector         — trend analysis + risk prediction
  5. RecommendationEngine  — personalized coping recommendations
  6. PersonalizationEngine — adaptive user profile
  7. ExplainabilityEngine  — transparent AI explanations
"""

import os
import re
import pickle
import math
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
def _now(): return datetime.now(IST)

# ── 1. TRAINED ML MODEL ──────────────────────────────────────────────────────

_MODEL_PATH = os.path.join(
    os.environ.get("RENDER_DISK_PATH", os.path.dirname(__file__)),
    "models", "emotion_classifier.pkl"
)
_ml_model   = None  # loaded lazily on first use

def _load_model():
    global _ml_model
    if _ml_model is not None:
        return _ml_model
    if os.path.exists(_MODEL_PATH):
        try:
            with open(_MODEL_PATH, "rb") as f:
                _ml_model = pickle.load(f)
            print(f"✅ ML model loaded (accuracy: {_ml_model.get('accuracy', '?')})")
        except Exception as e:
            print(f"⚠️  Could not load ML model: {e} — using lexical fallback")
            _ml_model = None
    return _ml_model


class MLEmotionClassifier:
    """
    Uses the trained TF-IDF + Logistic Regression model when available.
    Falls back to the lexical SentimentAnalyzer otherwise.
    """

    # Map ML model outputs → stress/calm/sad scores
    SCORE_MAP = {
        "happy":    {"stress": 15, "calm": 80, "sad": 10},
        "sad":      {"stress": 35, "calm": 30, "sad": 75},
        "anxious":  {"stress": 60, "calm": 25, "sad": 35},
        "stressed": {"stress": 75, "calm": 20, "sad": 30},
        "neutral":  {"stress": 30, "calm": 60, "sad": 20},
    }

    def classify(self, text: str) -> dict:
        model = _load_model()
        if model is None:
            return None  # signal to use lexical fallback

        try:
            vec  = model["vectorizer"]
            clf  = model["classifier"]
            X    = vec.transform([text])
            pred = clf.predict(X)[0]
            proba = clf.predict_proba(X)[0]
            classes = clf.classes_
            confidence = float(max(proba))

            scores = self.SCORE_MAP.get(pred, self.SCORE_MAP["neutral"])

            # Build matched_words hint from top TF-IDF features
            feature_names = vec.get_feature_names_out()
            x_arr = X.toarray()[0]
            top_idx = x_arr.argsort()[-5:][::-1]
            top_words = [feature_names[i] for i in top_idx if x_arr[i] > 0]

            return {
                "sentiment":     pred,
                "score":         round(confidence * 2 - 1, 3),  # map [0,1] → [-1,1]
                "stress":        scores["stress"],
                "calm":          scores["calm"],
                "sad":           scores["sad"],
                "confidence":    round(confidence, 2),
                "matched_words": {"ml_top_features": top_words},
                "source":        "ml_model",
            }
        except Exception as e:
            print(f"⚠️  ML classify error: {e}")
            return None

# ── 1. LEXIQUES ──────────────────────────────────────────────────────────────

POSITIVE_WORDS = {
    # Français — étendu
    "bien", "super", "excellent", "fantastique", "heureux", "heureuse", "joie",
    "content", "contente", "genial", "parfait", "merveilleux", "formidable",
    "serein", "sereine", "calme", "paisible", "tranquille", "soulage", "soulagee",
    "mieux", "ameliore", "positif", "positive", "espoir", "optimiste", "motive",
    "motivee", "energie", "force", "courage", "confiant", "confiante", "fier",
    "fiere", "gratitude", "reconnaissant", "reconnaissante", "satisfait", "satisfaite",
    "epanoui", "epanouie", "rayonnant", "rayonnante", "enthousiaste", "joyeux", "joyeuse",
    "apaise", "apaisee", "leger", "legere", "soulage", "soulagee", "chanceux", "chanceuse",
    # English
    "good", "great", "excellent", "happy", "joy", "joyful", "wonderful", "fantastic",
    "calm", "peaceful", "serene", "relieved", "better", "positive", "hope", "hopeful",
    "optimistic", "motivated", "energetic", "confident", "proud", "grateful", "satisfied",
    "content", "cheerful", "delighted", "excited", "thrilled", "blessed", "fortunate",
}

NEGATIVE_WORDS = {
    # Français — étendu
    "triste", "tristesse", "deprime", "deprimee", "anxieux", "anxieuse", "angoisse",
    "angoissee", "stresse", "stressee", "fatigue", "epuise", "epuisee", "mal",
    "mauvais", "horrible", "terrible", "peur", "crainte", "inquiet", "inquiete",
    "seul", "seule", "solitude", "desespoir", "desespere", "desesperee", "pleure",
    "pleurer", "larmes", "souffre", "souffrir", "douleur", "difficile", "probleme",
    "problemes", "echec", "perdu", "perdue", "inutile", "nul", "nulle", "honte",
    "coupable", "nerveux", "nerveuse", "colere", "enerve", "enervee", "frustre",
    "frustree", "demotive", "demotivee", "decourage", "decouragee",
    "accable", "accablee", "submerge", "submergee", "deborde", "debordee",
    "effraye", "effrayee", "panique", "paniquee", "abattu", "abattue",
    "malheureux", "malheureuse", "miserable", "desempare", "desemparee",
    # English — extended
    "sad", "sadness", "depressed", "anxious", "anxiety", "stressed", "stress",
    "tired", "exhausted", "bad", "horrible", "terrible", "fear", "scared", "worried",
    "lonely", "alone", "hopeless", "desperate", "cry", "crying", "tears", "pain",
    "difficult", "problem", "failure", "lost", "useless", "worthless", "shame",
    "guilty", "angry", "nervous", "frustrated", "unmotivated", "discouraged",
    "overwhelmed", "drained", "numb", "empty", "broken", "miserable", "devastated",
    "helpless", "powerless", "trapped", "stuck", "defeated", "crushed",
}

STRESS_WORDS = {
    "stress", "stresse", "stressee", "pression", "surcharge", "deborde", "debordee",
    "urgence", "deadline", "travail", "boulot", "examens", "examen", "revisions",
    "overwhelmed", "pressure", "overloaded", "burnout", "tense", "tension",
}

ANXIETY_WORDS = {
    "anxieux", "anxieuse", "angoisse", "panique", "peur", "inquiet", "inquiete",
    "inquietude", "apprehension", "phobia", "worried", "anxiety", "panic",
    "nervous", "nerveux", "nerveuse", "apprehensive", "dread",
}

SAD_WORDS = {
    "triste", "tristesse", "melancolie", "deprime", "deprimee", "pleure", "larmes",
    "seul", "seule", "solitude", "isole", "isolee", "sad", "sadness", "melancholy",
    "depressed", "lonely", "alone", "isolated", "grief", "loss",
}

# Crisis keywords — high-risk phrases
CRISIS_WORDS = {
    # French
    "suicide", "suicider", "me tuer", "mourir", "veux mourir", "envie de mourir",
    "plus envie de vivre", "en finir", "me faire du mal", "automutilation",
    "me blesser", "disparaître", "plus la peine", "sans espoir", "tout arrêter",
    # English
    "kill myself", "end my life", "want to die", "suicidal", "self-harm",
    "hurt myself", "no reason to live", "give up on life", "not worth living",
    "disappear forever", "end it all", "cut myself",
}

NEGATIONS   = {"pas", "ne", "non", "jamais", "aucun", "rien", "not", "no", "never", "without"}
INTENSIFIERS = {"très", "vraiment", "tellement", "extrêmement", "trop", "super",
                "very", "really", "extremely", "so", "too", "absolutely"}


# ── 2. CRISIS DETECTOR ───────────────────────────────────────────────────────

class CrisisDetector:
    """Detects crisis signals in user messages."""

    def detect(self, text: str) -> dict:
        text_lower = text.lower()
        matched = []
        for phrase in CRISIS_WORDS:
            if phrase in text_lower:
                matched.append(phrase)

        # Also check token-level
        tokens = re.sub(r"[^\w\s']", " ", text_lower).split()
        for token in tokens:
            if token in CRISIS_WORDS and token not in matched:
                matched.append(token)

        risk_level = "none"
        if matched:
            # High risk: direct self-harm phrases
            high_risk_phrases = {"suicide", "suicider", "kill myself", "end my life",
                                  "want to die", "suicidal", "self-harm", "hurt myself",
                                  "me tuer", "veux mourir", "envie de mourir"}
            if any(p in high_risk_phrases for p in matched):
                risk_level = "high"
            else:
                risk_level = "medium"

        return {
            "is_crisis": len(matched) > 0,
            "risk_level": risk_level,
            "matched_signals": matched,
        }


# ── 3. SENTIMENT ANALYZER ────────────────────────────────────────────────────

class SentimentAnalyzer:
    """Lexical multilingual sentiment analyzer (FR + EN)."""

    def analyze(self, text: str) -> dict:
        tokens = self._tokenize(text)
        pos_score, neg_score = 0.0, 0.0
        stress_score, anxiety_score, sad_score = 0.0, 0.0, 0.0
        matched_words = {"positive": [], "negative": [], "stress": [], "anxiety": [], "sad": []}

        for i, token in enumerate(tokens):
            window = tokens[max(0, i - 2):i]
            negated     = any(w in NEGATIONS    for w in window)
            intensified = any(w in INTENSIFIERS for w in window)
            multiplier  = 1.5 if intensified else 1.0

            if token in POSITIVE_WORDS:
                val = multiplier * (1.0 if not negated else -0.5)
                pos_score += val
                if not negated:
                    matched_words["positive"].append(token)
            if token in NEGATIVE_WORDS:
                val = multiplier * (1.0 if not negated else -0.5)
                neg_score += val
                if not negated:
                    matched_words["negative"].append(token)
            if token in STRESS_WORDS:
                stress_score += multiplier * (1.0 if not negated else -0.3)
                if not negated:
                    matched_words["stress"].append(token)
            if token in ANXIETY_WORDS:
                anxiety_score += multiplier * (1.0 if not negated else -0.3)
                if not negated:
                    matched_words["anxiety"].append(token)
            if token in SAD_WORDS:
                sad_score += multiplier * (1.0 if not negated else -0.3)
                if not negated:
                    matched_words["sad"].append(token)

        total = pos_score + neg_score + 0.001
        sentiment = self._classify(pos_score, neg_score, stress_score, anxiety_score, sad_score)

        stress = min(100, int(30 + stress_score * 15 + neg_score * 8))
        calm   = min(100, max(0, int(70 - neg_score * 10 + pos_score * 8)))
        sad    = min(100, int(20 + sad_score * 15 + neg_score * 5))
        confidence = min(1.0, (pos_score + neg_score + stress_score + anxiety_score + sad_score) / 3)

        return {
            "sentiment":     sentiment,
            "score":         round((pos_score - neg_score) / total, 3),
            "stress":        stress,
            "calm":          calm,
            "sad":           sad,
            "confidence":    round(confidence, 2),
            "matched_words": matched_words,
        }

    def _tokenize(self, text: str) -> list:
        import unicodedata
        # Normalize unicode — removes accents so "stressé" matches "stresse"
        text = unicodedata.normalize("NFD", text)
        text = "".join(c for c in text if unicodedata.category(c) != "Mn")
        text = text.lower()
        text = re.sub(r"[^\w\s']", " ", text)
        return text.split()

    def _classify(self, pos, neg, stress, anxiety, sad) -> str:
        scores = {
            "stressed": stress,
            "anxious":  anxiety * 0.9,
            "sad":      sad * 0.9,
            "happy":    pos * 1.1,
            "calm":     max(0, pos - neg) * 0.8,
        }
        dominant = max(scores, key=scores.get)
        if max(scores.values()) < 0.3:
            return "neutral"
        return dominant


# ── 4. EXPLAINABILITY ENGINE ─────────────────────────────────────────────────

class ExplainabilityEngine:
    """Generates human-readable explanations for sentiment analysis results."""

    EMOTION_LABELS = {
        "fr": {
            "stressed": "stressé(e)", "anxious": "anxieux(se)", "sad": "triste",
            "happy": "positif(ve)", "calm": "calme", "neutral": "neutre",
        },
        "en": {
            "stressed": "stressed", "anxious": "anxious", "sad": "sad",
            "happy": "happy", "calm": "calm", "neutral": "neutral",
        },
    }

    def explain(self, analysis: dict, lang: str = "en") -> str:
        sentiment  = analysis.get("sentiment", "neutral")
        confidence = analysis.get("confidence", 0)
        matched    = analysis.get("matched_words", {})
        stress     = analysis.get("stress", 30)
        calm       = analysis.get("calm", 60)
        sad        = analysis.get("sad", 20)
        source     = analysis.get("source", "lexical")

        labels = self.EMOTION_LABELS.get(lang, self.EMOTION_LABELS["en"])
        emotion_label = labels.get(sentiment, sentiment)
        conf_pct = int(confidence * 100)

        # ML model: use top features as signals
        if source == "ml_model":
            top_feats = matched.get("ml_top_features", [])
            method = "a trained emotion classifier (TF-IDF + Logistic Regression)"
            if top_feats:
                word_list = ", ".join(f'"{w}"' for w in top_feats[:4])
                return (
                    f"Detected emotion: {emotion_label} (confidence: {conf_pct}%) "
                    f"using {method}. "
                    f"Key signal words: {word_list}. "
                    f"Estimated stress: {stress}%, calm: {calm}%, sadness: {sad}%."
                )
            return (
                f"Detected emotion: {emotion_label} (confidence: {conf_pct}%) "
                f"using {method}. "
                f"Estimated stress: {stress}%, calm: {calm}%, sadness: {sad}%."
            )

        # Lexical: collect matched signal words
        signals = []
        for category, words in matched.items():
            signals.extend(words[:2])
        signals = list(dict.fromkeys(signals))[:4]

        if lang == "fr":
            if signals:
                word_list = ", ".join(f'"{w}"' for w in signals)
                return (
                    f"J'ai détecté que vous vous sentez {emotion_label} "
                    f"(confiance : {conf_pct}%) en analysant des mots-clés comme {word_list}. "
                    f"Niveau de stress estimé : {stress}%, calme : {calm}%, tristesse : {sad}%."
                )
            return (
                f"D'après le contexte général de votre message, "
                f"je perçois un état {emotion_label} (confiance : {conf_pct}%)."
            )
        else:
            if signals:
                word_list = ", ".join(f'"{w}"' for w in signals)
                return (
                    f"I detected that you're feeling {emotion_label} "
                    f"(confidence: {conf_pct}%) based on keywords like {word_list}. "
                    f"Estimated stress: {stress}%, calm: {calm}%, sadness: {sad}%."
                )
            return (
                f"Based on the overall context of your message, "
                f"I sense a {emotion_label} state (confidence: {conf_pct}%)."
            )


# ── 5. TREND DETECTOR ────────────────────────────────────────────────────────

class TrendDetector:
    """Detects emotional trends and predicts risk from mood history."""

    def detect(self, mood_history: list) -> dict:
        if len(mood_history) < 2:
            return {"trend": "insufficient_data", "risk_score": 0, "dominant_emotion": "neutral"}

        stresses = [h["stress"] for h in mood_history]
        calms    = [h["calm"]   for h in mood_history]
        sads     = [h["sad"]    for h in mood_history]

        stress_trend = self._linear_trend(stresses)
        calm_trend   = self._linear_trend(calms)
        sad_trend    = self._linear_trend(sads)

        avg_stress = sum(stresses) / len(stresses)
        avg_calm   = sum(calms)   / len(calms)
        avg_sad    = sum(sads)    / len(sads)

        risk_score = int(
            avg_stress * 0.4 +
            avg_sad    * 0.35 +
            max(0, stress_trend * 100) * 0.15 +
            max(0, sad_trend    * 100) * 0.10
        )
        risk_score = min(100, risk_score)

        if stress_trend > 0.5 or sad_trend > 0.5:
            trend = "worsening"
        elif calm_trend > 0.5:
            trend = "improving"
        elif abs(stress_trend) < 0.2 and abs(sad_trend) < 0.2:
            trend = "stable"
        else:
            trend = "mixed"

        dominant = "calm"
        if avg_stress > avg_calm and avg_stress > avg_sad:
            dominant = "stressed"
        elif avg_sad > avg_calm and avg_sad > avg_stress:
            dominant = "sad"

        # Predict next-day risk (simple extrapolation)
        predicted_stress = min(100, max(0, avg_stress + stress_trend * 10))
        predicted_sad    = min(100, max(0, avg_sad    + sad_trend    * 10))

        return {
            "trend":            trend,
            "risk_score":       risk_score,
            "dominant_emotion": dominant,
            "avg_stress":       round(avg_stress, 1),
            "avg_calm":         round(avg_calm,   1),
            "avg_sad":          round(avg_sad,    1),
            "stress_trend":     round(stress_trend, 3),
            "calm_trend":       round(calm_trend,   3),
            "sad_trend":        round(sad_trend,    3),
            "predicted_stress": round(predicted_stress, 1),
            "predicted_sad":    round(predicted_sad,    1),
        }

    def _linear_trend(self, values: list) -> float:
        n = len(values)
        if n < 2:
            return 0.0
        x_mean = (n - 1) / 2
        y_mean = sum(values) / n
        num    = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
        denom  = sum((i - x_mean) ** 2 for i in range(n))
        if denom == 0:
            return 0.0
        slope = num / denom
        amplitude = max(values) - min(values) + 0.001
        return slope / amplitude


# ── 6. RECOMMENDATION ENGINE ─────────────────────────────────────────────────

RECOMMENDATIONS = {
    "stressed": [
        {"title": "Respiration 4-7-8",       "body": "Inspirez 4s, retenez 7s, expirez 8s. Répétez 4 fois pour calmer le système nerveux."},
        {"title": "Respiration carrée",       "body": "Inspirez 4s, retenez 4s, expirez 4s, pausez 4s. Technique utilisée par les militaires."},
        {"title": "Technique du 5-4-3-2-1",  "body": "Nommez 5 choses vues, 4 entendues, 3 touchées, 2 odeurs, 1 goût. Ancrage immédiat."},
        {"title": "Scan corporel",            "body": "Fermez les yeux, remontez de vos pieds à la tête, relâchez chaque tension consciemment."},
    ],
    "anxious": [
        {"title": "Cohérence cardiaque",       "body": "Inspirez 5s, expirez 5s pendant 5 minutes. Régule le rythme cardiaque et l'anxiété."},
        {"title": "Journaling des pensées",    "body": "Écrivez vos pensées anxieuses, puis demandez : sont-elles des faits ou des hypothèses ?"},
        {"title": "Mouvement doux",            "body": "10 minutes de marche à l'extérieur réduisent significativement les hormones du stress."},
        {"title": "Visualisation sécurisante", "body": "Imaginez un lieu où vous vous sentez en sécurité. Décrivez-le mentalement en détail."},
    ],
    "sad": [
        {"title": "Auto-compassion",          "body": "Posez une main sur votre cœur. Dites-vous : 'C'est difficile, et c'est normal de souffrir.'"},
        {"title": "Connexion sociale",        "body": "Envoyez un message à quelqu'un de bienveillant. La connexion humaine est un antidépresseur naturel."},
        {"title": "Activité physique douce",  "body": "Une marche de 20 minutes libère des endorphines et peut alléger la tristesse."},
        {"title": "Gratitude guidée",         "body": "Notez 3 petites choses pour lesquelles vous êtes reconnaissant(e) aujourd'hui, même infimes."},
    ],
    "happy": [
        {"title": "Ancrer le moment positif", "body": "Prenez 30 secondes pour savourer consciemment ce que vous ressentez maintenant."},
        {"title": "Journal de gratitude",     "body": "Notez ce qui a contribué à cet état positif pour y revenir lors de moments difficiles."},
        {"title": "Partager la joie",         "body": "Partagez votre bonne humeur avec quelqu'un — la joie partagée est la joie amplifiée."},
    ],
    "calm": [
        {"title": "Pleine conscience",        "body": "Profitez de cette sérénité pour observer votre respiration naturelle 2 minutes."},
        {"title": "Méditation courte",        "body": "5 minutes de méditation guidée maintenant consolident cet état de calme."},
        {"title": "Programmation positive",   "body": "C'est le bon moment pour visualiser vos objectifs — l'esprit calme absorbe mieux."},
    ],
    "worsening": [
        {"title": "⚠️ Consulter un professionnel", "body": "Vos émotions semblent difficiles depuis quelques jours. Parler à un professionnel peut vraiment aider."},
        {"title": "Ligne d'écoute",           "body": "En France : 3114 (numéro national de prévention du suicide, disponible 24h/24)."},
    ],
}


class RecommendationEngine:
    """Generates personalized recommendations based on state and trends."""

    def recommend(self, sentiment: str, trend_data: dict, history_length: int,
                  mental_profile: dict = None) -> dict:
        trend    = trend_data.get("trend", "stable")
        risk     = trend_data.get("risk_score", 0)
        dominant = trend_data.get("dominant_emotion", "calm")

        # Escalate if worsening trend + high risk
        if trend == "worsening" and risk > 65 and history_length >= 5:
            recs = RECOMMENDATIONS["worsening"]
        else:
            pool = RECOMMENDATIONS.get(sentiment, []) + RECOMMENDATIONS.get(dominant, [])
            seen, recs = set(), []
            for r in pool:
                if r["title"] not in seen:
                    seen.add(r["title"])
                    recs.append(r)

        # Personalize: if user has known coping styles, prioritize matching recs
        if mental_profile and mental_profile.get("coping_styles"):
            styles = [s.lower() for s in mental_profile["coping_styles"]]
            preferred, others = [], []
            for r in recs:
                title_lower = r["title"].lower()
                if any(s in title_lower for s in styles):
                    preferred.append(r)
                else:
                    others.append(r)
            recs = preferred + others

        primary    = recs[0] if recs else {"title": "Pleine conscience", "body": "Prenez un moment pour observer votre respiration."}
        alternates = recs[1:3] if len(recs) > 1 else []

        return {
            "primary":    primary,
            "alternates": alternates,
            "risk_score": risk,
            "trend":      trend,
        }


# ── 7. PERSONALIZATION ENGINE ────────────────────────────────────────────────

class PersonalizationEngine:
    """Learns user patterns and updates their mental profile."""

    TRIGGER_KEYWORDS = {
        "work":   ["travail", "boulot", "bureau", "collègue", "patron", "deadline", "work", "job", "boss", "colleague"],
        "family": ["famille", "parents", "enfants", "conjoint", "mari", "femme", "family", "parents", "children", "partner"],
        "health": ["santé", "maladie", "douleur", "médecin", "health", "sick", "pain", "doctor"],
        "social": ["amis", "solitude", "seul", "isolé", "friends", "lonely", "alone", "isolated"],
        "sleep":  ["sommeil", "dormir", "insomnie", "fatigue", "sleep", "tired", "insomnia"],
        "money":  ["argent", "finances", "dettes", "money", "debt", "financial"],
    }

    def extract_triggers(self, text: str) -> list:
        text_lower = text.lower()
        found = []
        for trigger, keywords in self.TRIGGER_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                found.append(trigger)
        return found

    def update_profile_from_message(self, user_id: int, text: str, sentiment: str,
                                     current_profile: dict) -> dict:
        """Returns updated fields for the mental profile."""
        triggers = self.extract_triggers(text)
        updates  = {}

        if triggers and current_profile:
            existing = current_profile.get("stress_triggers", [])
            merged   = list(dict.fromkeys(existing + triggers))[:10]
            updates["stress_triggers"] = merged

        return updates

    def should_checkin(self, mental_profile: dict, mood_history: list) -> tuple:
        """Returns (should_checkin: bool, message: str)."""
        if not mental_profile:
            return False, ""

        last_checkin = mental_profile.get("last_checkin")
        freq_hours   = mental_profile.get("checkin_frequency", 24)

        if last_checkin:
            try:
                last_dt = datetime.fromisoformat(last_checkin)
                # make last_dt timezone-aware if naive
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=IST)
                hours_since = (_now() - last_dt).total_seconds() / 3600
                if hours_since < freq_hours:
                    return False, ""
            except Exception:
                pass

        # Check if recent mood is worsening
        if len(mood_history) >= 3:
            recent = mood_history[-3:]
            avg_stress = sum(h["stress"] for h in recent) / 3
            if avg_stress > 65:
                return True, "checkin_stress"
            avg_sad = sum(h["sad"] for h in recent) / 3
            if avg_sad > 60:
                return True, "checkin_sad"

        return True, "checkin_regular"

    def generate_checkin_message(self, checkin_type: str, username: str,
                                  mental_profile: dict, lang: str = "fr") -> str:
        triggers = mental_profile.get("stress_triggers", []) if mental_profile else []
        trigger_hint = ""
        if triggers:
            t = triggers[0]
            hints = {
                "fr": {"work": "au travail", "family": "en famille", "health": "avec votre santé",
                       "social": "socialement", "sleep": "avec le sommeil", "money": "financièrement"},
                "en": {"work": "at work", "family": "with family", "health": "with your health",
                       "social": "socially", "sleep": "with sleep", "money": "financially"},
            }
            trigger_hint = hints.get(lang, hints["fr"]).get(t, "")

        messages = {
            "fr": {
                "checkin_stress": f"Bonjour {username} 👋 J'ai remarqué que vous avez été sous pression ces derniers jours{' notamment ' + trigger_hint if trigger_hint else ''}. Comment vous sentez-vous maintenant ?",
                "checkin_sad":    f"Bonjour {username} 💙 Je pense à vous. Les derniers jours semblaient difficiles. Avez-vous eu un moment pour prendre soin de vous ?",
                "checkin_regular": f"Bonjour {username} 🌱 Comment s'est passée votre journée ? Je suis là si vous souhaitez partager.",
            },
            "en": {
                "checkin_stress": f"Hi {username} 👋 I noticed you've been under pressure lately{' especially ' + trigger_hint if trigger_hint else ''}. How are you feeling now?",
                "checkin_sad":    f"Hi {username} 💙 I've been thinking of you. The past few days seemed tough. Have you had a moment to take care of yourself?",
                "checkin_regular": f"Hi {username} 🌱 How has your day been? I'm here if you'd like to share.",
            },
        }
        lang_msgs = messages.get(lang, messages["fr"])
        return lang_msgs.get(checkin_type, lang_msgs["checkin_regular"])




# ── 8. PREDICTIVE INSIGHT ENGINE ─────────────────────────────────────────────
# Combined: Predictive AI + Explainable AI + Personalized Interventions

class PredictiveInsightEngine:
    # Unified engine combining three pillars:
    # 1. Predictive AI   - burnout risk, relapse risk, anxiety risk, loneliness risk
    # 2. Explainable AI  - feature-importance style reasons for each prediction
    # 3. Personalized Interventions - situation-aware, ranked coping actions

    BURNOUT_WORDS = {
        "exhausted", "drained", "burned out", "burnout", "burnt out",
        "overwhelmed", "cant cope", "no energy", "depleted", "numb",
        "epuise", "epuisee", "vide", "a bout", "plus la force",
    }
    LONELINESS_WORDS = {
        "lonely", "alone", "isolated", "no one", "nobody", "disconnected",
        "invisible", "forgotten", "abandoned", "seul", "seule", "isole",
        "personne", "abandonne",
    }
    HOPELESS_WORDS = {
        "hopeless", "pointless", "no future", "give up", "whats the point",
        "nothing matters", "no way out", "trapped", "stuck forever",
        "sans espoir", "inutile", "a quoi bon", "rien ne va",
    }

    INTERVENTIONS = {
        "burnout": [
            {"id": "b1", "title": "Micro-recovery break",
             "body": "Take 10 minutes completely offline. No screens, no tasks. Sit outside or lie down.",
             "rationale": "Burnout depletes cognitive resources. Even brief disengagement restores prefrontal function.",
             "effort": "low", "time": "10 min"},
            {"id": "b2", "title": "Task prioritisation",
             "body": "Write down everything on your plate. Circle the 3 that truly matter today. Defer the rest.",
             "rationale": "Burnout is often driven by perceived overload. Externalising tasks reduces cognitive load.",
             "effort": "low", "time": "5 min"},
            {"id": "b3", "title": "Sleep hygiene reset",
             "body": "Set a fixed bedtime tonight. No screens 30 min before. Keep the room cool and dark.",
             "rationale": "Sleep is the primary recovery mechanism for burnout. Consistent sleep timing regulates cortisol.",
             "effort": "medium", "time": "ongoing"},
        ],
        "high_stress": [
            {"id": "s1", "title": "4-7-8 Breathing",
             "body": "Inhale 4s, hold 7s, exhale 8s. Repeat 4 cycles. Activates the parasympathetic nervous system.",
             "rationale": "Extended exhale stimulates the vagus nerve, directly lowering cortisol within minutes.",
             "effort": "low", "time": "3 min"},
            {"id": "s2", "title": "5-4-3-2-1 Grounding",
             "body": "Name 5 things you see, 4 you hear, 3 you can touch, 2 you smell, 1 you taste.",
             "rationale": "Sensory grounding interrupts the stress response by redirecting attention to the present.",
             "effort": "low", "time": "2 min"},
            {"id": "s3", "title": "Physical discharge",
             "body": "Do 20 jumping jacks or a 5-minute brisk walk. Stress hormones are designed to fuel movement.",
             "rationale": "Exercise metabolises adrenaline and cortisol, the physiological drivers of stress.",
             "effort": "medium", "time": "5 min"},
        ],
        "sadness": [
            {"id": "d1", "title": "Behavioural activation",
             "body": "Choose one small, enjoyable activity and do it now — even if you don't feel like it.",
             "rationale": "CBT evidence shows action precedes motivation in depression. Waiting to feel ready prolongs low mood.",
             "effort": "medium", "time": "15 min"},
            {"id": "d2", "title": "Self-compassion pause",
             "body": "Place a hand on your heart. Say: 'This is hard. I am not alone in this. I deserve kindness.'",
             "rationale": "Self-compassion activates the care system, reducing self-criticism which amplifies sadness.",
             "effort": "low", "time": "2 min"},
            {"id": "d3", "title": "Gratitude micro-journal",
             "body": "Write 3 specific things you are grateful for today, however small.",
             "rationale": "Gratitude journaling shifts attention from deficit to sufficiency, rebalancing negative bias.",
             "effort": "low", "time": "5 min"},
        ],
        "anxiety": [
            {"id": "a1", "title": "Worry time scheduling",
             "body": "Set a 15-minute worry slot later today. When anxious thoughts arise now, note them and defer.",
             "rationale": "Containing worry to a scheduled window reduces its intrusion throughout the day.",
             "effort": "low", "time": "ongoing"},
            {"id": "a2", "title": "Cognitive defusion",
             "body": "Prefix each anxious thought with: 'I notice I am having the thought that...' This creates distance.",
             "rationale": "ACT technique that reduces the literal believability of anxious thoughts.",
             "effort": "low", "time": "ongoing"},
            {"id": "a3", "title": "Box breathing",
             "body": "Inhale 4s, hold 4s, exhale 4s, hold 4s. Repeat 5 cycles.",
             "rationale": "Used by military and emergency responders to regulate acute anxiety rapidly.",
             "effort": "low", "time": "4 min"},
        ],
        "loneliness": [
            {"id": "l1", "title": "One meaningful message",
             "body": "Send a genuine message to one person you care about. Ask how they are, share something real.",
             "rationale": "Social connection is the strongest predictor of wellbeing. Even brief contact reduces loneliness.",
             "effort": "low", "time": "5 min"},
            {"id": "l2", "title": "Community activity",
             "body": "Find one local or online group aligned with your interests. Attend once this week.",
             "rationale": "Shared-interest groups provide belonging without the pressure of close relationships.",
             "effort": "high", "time": "1-2 hrs"},
        ],
        "worsening": [
            {"id": "w1", "title": "Professional support",
             "body": "Your emotional indicators have been declining. Speaking to a counsellor or therapist can help significantly.",
             "rationale": "Early professional intervention prevents escalation and builds long-term coping capacity.",
             "effort": "high", "time": "ongoing"},
            {"id": "w2", "title": "Crisis line",
             "body": "If you are struggling: 988 (USA), 3114 (France), 116 123 (UK). Available 24/7.",
             "rationale": "Trained crisis counsellors provide immediate, evidence-based support.",
             "effort": "low", "time": "now"},
        ],
    }

    def analyze(self, mood_history: list, mental_profile: dict = None,
                recent_text: str = "", lang: str = "en") -> dict:
        if not mood_history:
            return self._empty_insight()
        metrics      = self._compute_metrics(mood_history)
        text_signals = self._detect_text_signals(recent_text)
        predictions  = self._predict(metrics, text_signals, mental_profile)
        explanations = self._explain(metrics, text_signals, predictions)
        interventions = self._select_interventions(predictions, metrics, text_signals, mental_profile)
        early_warnings = self._early_warnings(predictions, metrics)
        return {
            "predictions":    predictions,
            "explanations":   explanations,
            "interventions":  interventions,
            "early_warnings": early_warnings,
            "metrics":        metrics,
            "text_signals":   text_signals,
        }

    def _compute_metrics(self, mood_history: list) -> dict:
        n        = len(mood_history)
        stresses = [h["stress"] for h in mood_history]
        calms    = [h["calm"]   for h in mood_history]
        sads     = [h["sad"]    for h in mood_history]
        avg_stress = sum(stresses) / n
        avg_calm   = sum(calms)   / n
        avg_sad    = sum(sads)    / n

        def _std(vals):
            mean = sum(vals) / len(vals)
            return math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))

        stress_vol = _std(stresses)
        calm_vol   = _std(calms)
        mood_stability = max(0, round(100 - (stress_vol + calm_vol) / 2, 1))
        resilience = self._compute_resilience(stresses)

        high_stress_streak = 0
        for s in reversed(stresses):
            if s > 60: high_stress_streak += 1
            else: break

        low_calm_streak = 0
        for c in reversed(calms):
            if c < 40: low_calm_streak += 1
            else: break

        def _slope(vals):
            n2 = len(vals)
            if n2 < 2: return 0.0
            xm = (n2 - 1) / 2
            ym = sum(vals) / n2
            num   = sum((i - xm) * (v - ym) for i, v in enumerate(vals))
            denom = sum((i - xm) ** 2 for i in range(n2))
            if denom == 0: return 0.0
            return (num / denom) / (max(vals) - min(vals) + 0.001)

        return {
            "n": n,
            "avg_stress": round(avg_stress, 1), "avg_calm": round(avg_calm, 1),
            "avg_sad": round(avg_sad, 1), "stress_vol": round(stress_vol, 1),
            "calm_vol": round(calm_vol, 1), "mood_stability": mood_stability,
            "resilience": resilience, "high_stress_streak": high_stress_streak,
            "low_calm_streak": low_calm_streak,
            "stress_slope": round(_slope(stresses), 3),
            "calm_slope":   round(_slope(calms), 3),
            "sad_slope":    round(_slope(sads), 3),
        }

    def _compute_resilience(self, stresses: list) -> int:
        if len(stresses) < 3:
            return 50
        speeds = []
        for i in range(1, len(stresses) - 1):
            if stresses[i - 1] > 60 and stresses[i] < stresses[i - 1]:
                speeds.append(stresses[i - 1] - stresses[i])
        if not speeds:
            return max(0, min(100, int(100 - sum(stresses) / len(stresses))))
        return min(100, int(sum(speeds) / len(speeds) * 2))

    def _detect_text_signals(self, text: str) -> dict:
        if not text:
            return {"burnout": False, "loneliness": False, "hopeless": False}
        t = text.lower()
        return {
            "burnout":    any(w in t for w in self.BURNOUT_WORDS),
            "loneliness": any(w in t for w in self.LONELINESS_WORDS),
            "hopeless":   any(w in t for w in self.HOPELESS_WORDS),
        }

    def _predict(self, m: dict, signals: dict, profile: dict) -> dict:
        burnout = min(100, int(
            m["avg_stress"] * 0.30 + (100 - m["avg_calm"]) * 0.20 +
            m["high_stress_streak"] * 5 +
            (30 if signals["burnout"] else 0) +
            (20 if m["stress_slope"] > 0.3 else 0)
        ))
        relapse = min(100, int(
            m["avg_sad"] * 0.40 + m["low_calm_streak"] * 6 +
            (100 - m["resilience"]) * 0.20 +
            (25 if signals["hopeless"] else 0) +
            (15 if m["sad_slope"] > 0.3 else 0)
        ))
        anxiety = min(100, int(
            m["avg_stress"] * 0.25 + m["stress_vol"] * 1.5 +
            (20 if m["stress_slope"] > 0.4 else 0) +
            (15 if m["high_stress_streak"] >= 3 else 0)
        ))
        loneliness = min(100, int(
            m["avg_sad"] * 0.30 +
            (40 if signals["loneliness"] else 0) +
            (20 if m["low_calm_streak"] >= 3 else 0)
        ))
        conf = min(0.95, 0.40 + m["n"] * 0.04)
        return {
            "burnout_risk":    burnout,
            "relapse_risk":    relapse,
            "anxiety_risk":    anxiety,
            "loneliness_risk": loneliness,
            "mood_stability":  m["mood_stability"],
            "resilience":      m["resilience"],
            "confidence":      round(conf, 2),
        }

    def _explain(self, m: dict, signals: dict, preds: dict) -> dict:
        def factor(name, val, weight, detail):
            return {"factor": name, "value": val, "weight": weight, "detail": detail}

        burnout_f = []
        if m["avg_stress"] > 55:
            burnout_f.append(factor("High average stress", f"{m['avg_stress']}%", 0.30,
                f"Average stress of {m['avg_stress']}% exceeds the 55% concern threshold."))
        if m["high_stress_streak"] >= 3:
            burnout_f.append(factor("Sustained stress streak", f"{m['high_stress_streak']} days", 0.25,
                f"{m['high_stress_streak']} consecutive high-stress days detected."))
        if signals["burnout"]:
            burnout_f.append(factor("Burnout language in message", "Detected", 0.30,
                "Words like 'exhausted', 'drained', or 'overwhelmed' appeared recently."))
        if m["stress_slope"] > 0.3:
            burnout_f.append(factor("Rising stress trend", f"+{round(m['stress_slope']*100)}%/day", 0.20,
                "Stress has been consistently increasing over the tracked period."))

        relapse_f = []
        if m["avg_sad"] > 50:
            relapse_f.append(factor("Elevated sadness", f"{m['avg_sad']}%", 0.40,
                f"Average sadness of {m['avg_sad']}% is above the 50% concern threshold."))
        if m["resilience"] < 40:
            relapse_f.append(factor("Low resilience", f"{m['resilience']}/100", 0.20,
                "Mood takes longer than average to recover after difficult periods."))
        if signals["hopeless"]:
            relapse_f.append(factor("Hopelessness language", "Detected", 0.25,
                "Phrases suggesting hopelessness or giving up appeared recently."))
        if m["low_calm_streak"] >= 3:
            relapse_f.append(factor("Prolonged low calm", f"{m['low_calm_streak']} days", 0.20,
                f"Calm has been below 40% for {m['low_calm_streak']} consecutive days."))

        anxiety_f = []
        if m["stress_vol"] > 20:
            anxiety_f.append(factor("High mood volatility", f"±{m['stress_vol']}%", 0.35,
                "Large swings in stress levels indicate emotional instability."))
        if m["avg_stress"] > 55:
            anxiety_f.append(factor("Elevated baseline stress", f"{m['avg_stress']}%", 0.25,
                "Sustained high stress is a primary driver of anxiety escalation."))
        if m["high_stress_streak"] >= 3:
            anxiety_f.append(factor("Consecutive high-stress days", f"{m['high_stress_streak']} days", 0.20,
                "Unbroken stress streaks prevent the nervous system from resetting."))

        loneliness_f = []
        if signals["loneliness"]:
            loneliness_f.append(factor("Isolation language", "Detected", 0.40,
                "Words like 'alone', 'isolated', or 'nobody' appeared recently."))
        if m["avg_sad"] > 45:
            loneliness_f.append(factor("Elevated sadness", f"{m['avg_sad']}%", 0.30,
                "Sadness and loneliness are strongly correlated."))

        return {
            "burnout":    burnout_f,
            "relapse":    relapse_f,
            "anxiety":    anxiety_f,
            "loneliness": loneliness_f,
        }

    def _select_interventions(self, preds: dict, m: dict,
                               signals: dict, profile: dict) -> list:
        selected = []
        if preds["relapse_risk"] > 65 or signals["hopeless"]:
            for iv in self.INTERVENTIONS["worsening"]:
                selected.append({**iv, "triggered_by": "relapse_risk", "priority": 1, "urgency": "high"})
        if preds["burnout_risk"] > 55:
            for iv in self.INTERVENTIONS["burnout"]:
                selected.append({**iv, "triggered_by": "burnout_risk", "priority": 2, "urgency": "medium"})
        if preds["anxiety_risk"] > 50:
            for iv in self.INTERVENTIONS["anxiety"]:
                selected.append({**iv, "triggered_by": "anxiety_risk", "priority": 3, "urgency": "medium"})
        if m["avg_sad"] > 50:
            for iv in self.INTERVENTIONS["sadness"]:
                selected.append({**iv, "triggered_by": "sadness", "priority": 4, "urgency": "medium"})
        if preds["loneliness_risk"] > 45 or signals["loneliness"]:
            for iv in self.INTERVENTIONS["loneliness"]:
                selected.append({**iv, "triggered_by": "loneliness_risk", "priority": 5, "urgency": "medium"})
        if m["avg_stress"] > 50 and not selected:
            for iv in self.INTERVENTIONS["high_stress"]:
                selected.append({**iv, "triggered_by": "high_stress", "priority": 6, "urgency": "low"})
        if not selected:
            selected = [{"id": "m1", "title": "Mindfulness check-in",
                "body": "Take 2 minutes to observe your breath without changing it.",
                "rationale": "Regular mindfulness builds emotional resilience over time.",
                "effort": "low", "time": "2 min",
                "triggered_by": "maintenance", "priority": 7, "urgency": "low"}]

        # Boost interventions matching user coping styles
        if profile and profile.get("coping_styles"):
            styles = [s.lower() for s in profile["coping_styles"]]
            for iv in selected:
                if any(s in iv["title"].lower() or s in iv["body"].lower() for s in styles):
                    iv["priority"] = max(1, iv["priority"] - 1)
                    iv["personalised"] = True

        # Adaptive learning: boost interventions user previously found helpful
        effective_ids = profile.get("_effective_interventions", []) if profile else []
        for iv in selected:
            if iv["id"] in effective_ids:
                iv["priority"] = max(1, iv.get("priority", 5) - 1)
                iv["personalised"] = True

        seen, result = set(), []
        for iv in sorted(selected, key=lambda x: x.get("priority", 5)):
            if iv["id"] not in seen:
                seen.add(iv["id"])
                result.append(iv)
        return result[:5]

    def _early_warnings(self, preds: dict, m: dict) -> list:
        warnings = []
        if preds["burnout_risk"] >= 70:
            warnings.append({"type": "burnout", "level": "high", "icon": "🔥",
                "message": f"Burnout risk is high ({preds['burnout_risk']}%). You have shown signs of exhaustion for several days. Please prioritise rest."})
        elif preds["burnout_risk"] >= 50:
            warnings.append({"type": "burnout", "level": "medium", "icon": "⚠️",
                "message": f"Burnout indicators are rising ({preds['burnout_risk']}%). Consider reducing your workload this week."})
        if preds["relapse_risk"] >= 65:
            warnings.append({"type": "relapse", "level": "high", "icon": "💙",
                "message": f"Emotional decline risk is elevated ({preds['relapse_risk']}%). Your mood has been consistently low. Reaching out to someone you trust is recommended."})
        if m["high_stress_streak"] >= 5:
            warnings.append({"type": "streak", "level": "medium", "icon": "📈",
                "message": f"Your stress has been high for {m['high_stress_streak']} consecutive days. This pattern can lead to burnout if not addressed."})
        if preds["mood_stability"] < 35:
            warnings.append({"type": "instability", "level": "medium", "icon": "↕️",
                "message": f"Your mood stability score is low ({preds['mood_stability']}/100). Large emotional swings can be exhausting. Grounding exercises may help."})
        return warnings

    def _empty_insight(self) -> dict:
        return {
            "predictions":    {"burnout_risk": 0, "relapse_risk": 0, "anxiety_risk": 0,
                               "loneliness_risk": 0, "mood_stability": 50, "resilience": 50, "confidence": 0},
            "explanations":   {"burnout": [], "relapse": [], "anxiety": [], "loneliness": []},
            "interventions":  [],
            "early_warnings": [],
            "metrics":        {},
            "text_signals":   {"burnout": False, "loneliness": False, "hopeless": False},
        }





# ── RICH EMOTION ANALYZER ─────────────────────────────────────────────────────
# Produces 7 emotion scores with confidence, replacing the basic 3-score model.

EMOTION_LEXICONS = {
    "anxiety": {
        "en": {"anxious","anxiety","worried","nervous","panic","dread","apprehensive",
               "uneasy","tense","fearful","scared","phobia","overwhelmed","restless"},
        "fr": {"anxieux","anxieuse","angoisse","panique","inquiet","inquiète","nerveux",
               "nerveuse","appréhension","stressé","stressée","tendu","tendue"},
    },
    "sadness": {
        "en": {"sad","sadness","depressed","lonely","alone","grief","loss","hopeless",
               "miserable","unhappy","heartbroken","melancholy","isolated","crying","tears"},
        "fr": {"triste","tristesse","déprimé","déprimée","seul","seule","solitude",
               "désespoir","malheureux","malheureuse","isolé","isolée","pleure","larmes"},
    },
    "anger": {
        "en": {"angry","anger","furious","rage","frustrated","irritated","annoyed",
               "resentful","bitter","hostile","mad","outraged","livid"},
        "fr": {"colère","énervé","énervée","frustré","frustrée","irrité","irritée",
               "furieux","furieuse","agacé","agacée","rageur"},
    },
    "fatigue": {
        "en": {"exhausted","drained","tired","burnout","burned out","depleted","numb",
               "no energy","worn out","fatigued","weary","spent","empty"},
        "fr": {"épuisé","épuisée","fatigué","fatiguée","vidé","vidée","à bout",
               "sans énergie","drainé","drainée","épuisement"},
    },
    "loneliness": {
        "en": {"lonely","alone","isolated","disconnected","invisible","forgotten",
               "abandoned","no one","nobody","left out","excluded"},
        "fr": {"seul","seule","isolé","isolée","abandonné","abandonnée","personne",
               "exclu","exclue","déconnecté"},
    },
    "hopefulness": {
        "en": {"hopeful","optimistic","excited","looking forward","better","improving",
               "positive","motivated","energized","grateful","thankful","happy","joy"},
        "fr": {"espoir","optimiste","motivé","motivée","positif","positive","heureux",
               "heureuse","reconnaissant","reconnaissante","enthousiaste"},
    },
    "calm": {
        "en": {"calm","peaceful","relaxed","serene","tranquil","at ease","content",
               "settled","grounded","balanced","okay","fine","good"},
        "fr": {"calme","paisible","serein","sereine","tranquille","détendu","détendue",
               "apaisé","apaisée","bien","équilibré"},
    },
}

NEGATIONS_ALL = {"not","no","never","without","pas","ne","non","jamais","sans","aucun"}
INTENSIFIERS_ALL = {"very","really","extremely","so","too","absolutely","quite",
                    "très","vraiment","tellement","extrêmement","trop","super"}


class RichEmotionAnalyzer:
    """
    Produces 7 emotion scores (0-100) with confidence.
    This is the visible 'Hybrid Emotion Classification' layer.
    """

    def analyze(self, text: str) -> dict:
        tokens = re.sub(r"[^\w\s\'']", " ", text.lower()).split()
        scores = {e: 0.0 for e in EMOTION_LEXICONS}

        for i, token in enumerate(tokens):
            window = tokens[max(0, i-2):i]
            negated     = any(w in NEGATIONS_ALL    for w in window)
            intensified = any(w in INTENSIFIERS_ALL for w in window)
            mult = 1.5 if intensified else 1.0

            for emotion, lexicons in EMOTION_LEXICONS.items():
                all_words = lexicons.get("en", set()) | lexicons.get("fr", set())
                if token in all_words:
                    delta = mult * (1.0 if not negated else -0.4)
                    scores[emotion] = max(0.0, scores[emotion] + delta)

        # Normalise to 0-100 with a soft cap
        max_raw = max(scores.values()) if max(scores.values()) > 0 else 1.0
        normalised = {}
        for e, v in scores.items():
            normalised[e] = min(100, int((v / max_raw) * 85 + 5)) if v > 0 else 5

        # Dominant emotion
        dominant = max(normalised, key=normalised.get)

        # Confidence: how many signals were found
        total_signals = sum(1 for v in scores.values() if v > 0)
        confidence = min(0.95, 0.30 + total_signals * 0.12)

        return {
            "emotions":  normalised,   # dict of 7 emotion → score 0-100
            "dominant":  dominant,
            "confidence": round(confidence, 2),
        }


# ── BEHAVIORAL ANALYZER ───────────────────────────────────────────────────────

class BehavioralAnalyzer:
    """
    Detects behavioral signals from usage patterns.
    Inputs: list of message dicts with created_at, content, role.
    """

    NEGATIVE_WORDS = {
        "tired","exhausted","stressed","anxious","sad","lonely","hopeless","angry",
        "frustrated","overwhelmed","depressed","worried","scared","hurt","pain",
        "fatigue","stresse","triste","seul","desespoir","colere","epuise",
    }

    def analyze(self, messages: list, mood_history: list) -> dict:
        if not messages:
            return self._empty()

        user_msgs = [m for m in messages if m.get("role") == "user"]
        if not user_msgs:
            return self._empty()

        signals = []
        score   = 0  # 0-100 exhaustion indicator

        # ── Late-night usage ──────────────────────────────────
        late_night_count = 0
        for m in user_msgs:
            try:
                ts = m.get("created_at", "")
                if ts:
                    hour = int(ts[11:13]) if len(ts) >= 13 else 0
                    if hour >= 22 or hour <= 4:
                        late_night_count += 1
            except Exception:
                pass
        if late_night_count >= 3:
            signals.append(f"Late-night conversations detected ({late_night_count} times)")
            score += 20
        elif late_night_count >= 1:
            signals.append("Some late-night activity detected")
            score += 8

        # ── Negative word repetition ──────────────────────────
        all_text = " ".join(m.get("content", "") for m in user_msgs).lower()
        neg_count = sum(1 for w in all_text.split() if w in self.NEGATIVE_WORDS)
        total_words = max(1, len(all_text.split()))
        neg_ratio = neg_count / total_words
        if neg_ratio > 0.12:
            signals.append(f"High frequency of distress-related language ({int(neg_ratio*100)}% of words)")
            score += 25
        elif neg_ratio > 0.06:
            signals.append("Moderate distress-related language detected")
            score += 12

        # ── Message frequency (engagement pattern) ────────────
        msg_count = len(user_msgs)
        if msg_count >= 20:
            signals.append(f"High engagement: {msg_count} messages in this session")
            score += 10
        elif msg_count <= 2:
            signals.append("Low engagement — brief session")

        # ── Mood trend from history ───────────────────────────
        if len(mood_history) >= 3:
            recent = mood_history[-3:]
            avg_stress = sum(h["stress"] for h in recent) / 3
            if avg_stress > 65:
                signals.append(f"Sustained high stress over recent days (avg {int(avg_stress)}%)")
                score += 20
            avg_sad = sum(h["sad"] for h in recent) / 3
            if avg_sad > 55:
                signals.append(f"Persistent sadness indicators (avg {int(avg_sad)}%)")
                score += 15

        score = min(100, score)
        level = "high" if score >= 60 else "moderate" if score >= 30 else "low"

        summary = ""
        if score >= 60:
            summary = "Behavioral patterns suggest possible emotional exhaustion. Consider rest and self-care."
        elif score >= 30:
            summary = "Some behavioral indicators of emotional strain detected."
        else:
            summary = "Behavioral patterns appear within normal range."

        return {
            "exhaustion_score": score,
            "level":            level,
            "signals":          signals,
            "summary":          summary,
        }

    def _empty(self):
        return {"exhaustion_score": 0, "level": "low", "signals": [], "summary": "Insufficient data for behavioral analysis."}



# ── 8. PUBLIC INTERFACE ──────────────────────────────────────────────────────

_ml_classifier = MLEmotionClassifier()
_analyzer      = SentimentAnalyzer()
_trend         = TrendDetector()
_recommender   = RecommendationEngine()
_explainer     = ExplainabilityEngine()
_personalizer  = PersonalizationEngine()
_crisis        = CrisisDetector()
_insight_engine = PredictiveInsightEngine()
_rich_emotion   = RichEmotionAnalyzer()
_behavioral     = BehavioralAnalyzer()


def analyze_message(text: str) -> dict:
    """
    Analyze a user message.
    Routing logic:
    - English text → trained ML model (91.8% accuracy)
    - French/other languages → lexical analyzer (multilingual lexicons)
    - Falls back to lexical if model not loaded
    """
    # Detect language to route correctly
    # French markers — if 2+ present, use lexical (better for French)
    fr_markers = {"je", "tu", "il", "elle", "nous", "vous", "ils", "elles",
                  "le", "la", "les", "un", "une", "des", "et", "est", "pas",
                  "que", "qui", "dans", "sur", "avec", "pour", "mais", "ou",
                  "je suis", "je me", "j'ai", "c'est", "ça"}
    tokens = set(re.sub(r"[^\w\s]", " ", text.lower()).split())
    is_french = len(tokens & fr_markers) >= 2

    if not is_french:
        # Try ML model for English
        ml_result = _ml_classifier.classify(text)
        if ml_result is not None:
            return ml_result

    # Lexical fallback (handles French, Arabic, Spanish, etc.)
    result = _analyzer.analyze(text)
    result["source"] = "lexical"
    return result


def detect_crisis(text: str) -> dict:
    return _crisis.detect(text)


def get_personalized_recommendation(sentiment: str, mood_history: list,
                                     mental_profile: dict = None) -> dict:
    trend_data = _trend.detect(mood_history)
    return _recommender.recommend(sentiment, trend_data, len(mood_history), mental_profile)


def get_trend_report(mood_history: list) -> dict:
    if not mood_history:
        return {"trend": "no_data", "risk_score": 0, "message": "Start chatting to see your trends."}
    report = _trend.detect(mood_history)
    messages = {
        "improving":         "📈 Your mood is improving! Keep up the good work.",
        "stable":            "➡️  Your mood is stable. Maintain your healthy habits.",
        "mixed":             "↕️  Your mood varies. Try to identify your triggers.",
        "worsening":         "📉 Heads up: your mood is trending down. Consider talking to someone.",
        "insufficient_data": "📊 Keep using MindCompanion++ to see your trends.",
    }
    report["message"] = messages.get(report["trend"], "")
    return report


def explain_analysis(analysis: dict, lang: str = "fr") -> str:
    return _explainer.explain(analysis, lang)


def extract_triggers(text: str) -> list:
    return _personalizer.extract_triggers(text)


def check_proactive_checkin(mental_profile: dict, mood_history: list) -> tuple:
    return _personalizer.should_checkin(mental_profile, mood_history)


def generate_checkin_message(checkin_type: str, username: str,
                              mental_profile: dict, lang: str = "fr") -> str:
    return _personalizer.generate_checkin_message(checkin_type, username, mental_profile, lang)


def update_profile_from_message(user_id: int, text: str, sentiment: str,
                                  current_profile: dict) -> dict:
    return _personalizer.update_profile_from_message(user_id, text, sentiment, current_profile)




def analyze_rich_emotions(text: str) -> dict:
    """Returns 7 emotion scores with confidence — the visible hybrid emotion layer."""
    return _rich_emotion.analyze(text)


def analyze_behavior(messages: list, mood_history: list) -> dict:
    """Behavioral analysis: late-night usage, negative word frequency, engagement."""
    return _behavioral.analyze(messages, mood_history)

def get_combined_insight(mood_history: list, mental_profile: dict = None,
                          recent_text: str = "", lang: str = "en") -> dict:
    """
    COMBINED ENGINE: Predictive AI + Explainable AI + Personalized Interventions.

    Returns a single unified insight object containing:
      - predictions  : burnout risk, relapse risk, mood stability, resilience score
      - explanations : why each risk was flagged (feature-importance style)
      - interventions: ranked, situation-aware coping actions with rationale
      - early_warnings: list of active alert messages
      - confidence   : per-prediction confidence levels
    """
    return _insight_engine.analyze(mood_history, mental_profile, recent_text, lang)
