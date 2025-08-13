from deep_translator import GoogleTranslator

def translate_text(text: str, target_lang: str) -> str:
    lang_map = {
        "English": "en",
        "Hindi": "hi",
        "Tamil": "ta",
        "Telugu": "te",
        "Malayalam": "ml"
    }
    target_code = lang_map.get(target_lang, "en")
    if target_code == "en":
        return text
    try:
        translated = GoogleTranslator(source='auto', target=target_code).translate(text)
        return translated
    except Exception:
        return text
