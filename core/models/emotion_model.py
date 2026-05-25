try:
    import torch
    import torch.nn.functional as F
except ImportError:
    torch = None
    F = None
try:
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
except ImportError:
    AutoModelForSequenceClassification = None
    AutoTokenizer = None


device = torch.device("cuda" if torch and torch.cuda.is_available() else "cpu") if torch else None

EMOTION_MODEL_NAME = "SamLowe/roberta-base-go_emotions"
SENTIMENT_MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"

emotion_tokenizer = None
emotion_model = None
sentiment_tokenizer = None
sentiment_model = None
models_available = None
load_error = ""


def _neutral_result():
    return {
        "emotion": "neutral",
        "confidence": 0.0,
        "sentiment": "NEUTRAL",
    }


def _load_models():
    global emotion_tokenizer
    global emotion_model
    global sentiment_tokenizer
    global sentiment_model
    global models_available
    global load_error

    if models_available is not None:
        return models_available

    if torch is None or F is None:
        models_available = False
        load_error = "torch is not installed"
        return False

    if AutoTokenizer is None or AutoModelForSequenceClassification is None:
        models_available = False
        load_error = "transformers is not installed"
        return False

    try:
        emotion_tokenizer = AutoTokenizer.from_pretrained(EMOTION_MODEL_NAME)
        emotion_model = AutoModelForSequenceClassification.from_pretrained(EMOTION_MODEL_NAME)
        emotion_model.to(device)
        emotion_model.eval()

        sentiment_tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL_NAME)
        sentiment_model = AutoModelForSequenceClassification.from_pretrained(SENTIMENT_MODEL_NAME)
        sentiment_model.to(device)
        sentiment_model.eval()

        models_available = True
        load_error = ""
    except Exception as e:
        models_available = False
        load_error = str(e)
        print(f"Emotion model unavailable; using neutral fallback: {e}")

    return models_available


def _predict_sentiment(text):
    if not _load_models():
        return "NEUTRAL", 0.0

    inputs = sentiment_tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512,
    ).to(device)

    with torch.no_grad():
        outputs = sentiment_model(**inputs)

    probs = F.softmax(outputs.logits, dim=-1)
    confidence, pred_class = torch.max(probs, dim=1)

    label_map = sentiment_model.config.id2label
    sentiment_label = label_map[pred_class.item()]

    return sentiment_label.upper(), confidence.item()


def _predict_emotion(text):
    if not _load_models():
        return "neutral", 0.0

    inputs = emotion_tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512,
    ).to(device)

    with torch.no_grad():
        outputs = emotion_model(**inputs)

    probs = F.softmax(outputs.logits, dim=-1)
    confidence, pred_class = torch.max(probs, dim=1)

    emotion_label = emotion_model.config.id2label[pred_class.item()]

    return emotion_label, confidence.item()


def _hybrid_predict(text):
    if not _load_models():
        return _neutral_result()

    emotion, emotion_conf = _predict_emotion(text)
    sentiment, sentiment_conf = _predict_sentiment(text)

    positive_emotions = ["joy", "love", "admiration", "gratitude", "excitement"]
    negative_emotions = [
        "sadness",
        "anger",
        "fear",
        "disgust",
        "disappointment",
        "grief",
        "remorse",
    ]

    if sentiment == "NEGATIVE" and emotion in positive_emotions:
        emotion_conf *= 0.4

    if sentiment == "POSITIVE" and emotion in negative_emotions:
        emotion_conf *= 0.4

    return {
        "emotion": emotion,
        "confidence": round(emotion_conf, 4),
        "sentiment": sentiment,
    }


def predict_emotion(text: str):
    result = _hybrid_predict(text)

    if result["confidence"] < 0.55:
        result["emotion"] = "uncertain"
        result["sentiment"] = "NEUTRAL"

    return result


def predict_emotion_raw(text: str):
    return _hybrid_predict(text)
