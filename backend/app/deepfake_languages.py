"""Registry of languages for Cordon's Multilingual Audio Deepfake Awareness Lab.

Availability is determined strictly by whether pre-generated, verified audio
assets actually exist in the media manifest. Languages without generated media
are marked unavailable in the API and hidden from the learner UI selector.

Voice configs use native neural voices with ZERO pitch shifting (0Hz) so speech
stays natural, warm and free of robotic formant artifacts.
"""

from __future__ import annotations

DEEPFAKE_LANGUAGES: list[dict] = [
    # --- Indian languages (10) ---
    {
        "code": "en",
        "name": "English",
        "native_name": "English",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_bank": ("en-US-ChristopherNeural", "-1%", "+0Hz"),
            "female_mgr": ("en-US-AvaMultilingualNeural", "+2%", "+0Hz"),
            "male_tech": ("en-US-AndrewMultilingualNeural", "+1%", "+0Hz"),
            "male_young": ("en-US-BrianMultilingualNeural", "+4%", "+0Hz"),
            "female_hr": ("en-IN-NeerjaExpressiveNeural", "+1%", "+0Hz"),
            "male_exec": ("en-US-EricNeural", "-1%", "+0Hz"),
            "male_official": ("en-GB-OliverNeural", "-2%", "+0Hz"),
            "female_officer": ("en-US-EmmaMultilingualNeural", "+2%", "+0Hz"),
            "female_anchor": ("en-US-AriaNeural", "+0%", "+0Hz"),
            "female_prof": ("en-IN-NeerjaNeural", "-2%", "+0Hz"),
        },
        "priority": 1,
    },
    {
        "code": "hi",
        "name": "Hindi",
        "native_name": "हिन्दी",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_bank": ("hi-IN-MadhurNeural", "-1%", "+0Hz"),
            "female_mgr": ("hi-IN-SwaraNeural", "+3%", "+0Hz"),
            "male_tech": ("hi-IN-MadhurNeural", "+2%", "+0Hz"),
            "male_young": ("hi-IN-MadhurNeural", "+4%", "+0Hz"),
            "female_hr": ("hi-IN-SwaraNeural", "+1%", "+0Hz"),
            "male_exec": ("hi-IN-MadhurNeural", "-2%", "+0Hz"),
            "male_official": ("hi-IN-MadhurNeural", "-3%", "+0Hz"),
            "female_officer": ("hi-IN-SwaraNeural", "+2%", "+0Hz"),
            "female_anchor": ("hi-IN-SwaraNeural", "+0%", "+0Hz"),
            "female_prof": ("hi-IN-SwaraNeural", "-2%", "+0Hz"),
        },
        "priority": 2,
    },
    {
        "code": "mr",
        "name": "Marathi",
        "native_name": "मराठी",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_bank": ("mr-IN-ManoharNeural", "-1%", "+0Hz"),
            "female_mgr": ("mr-IN-AarohiNeural", "+3%", "+0Hz"),
            "male_tech": ("mr-IN-ManoharNeural", "+2%", "+0Hz"),
            "male_young": ("mr-IN-ManoharNeural", "+4%", "+0Hz"),
            "female_hr": ("mr-IN-AarohiNeural", "+1%", "+0Hz"),
            "male_exec": ("mr-IN-ManoharNeural", "-2%", "+0Hz"),
            "male_official": ("mr-IN-ManoharNeural", "-3%", "+0Hz"),
            "female_officer": ("mr-IN-AarohiNeural", "+2%", "+0Hz"),
            "female_anchor": ("mr-IN-AarohiNeural", "+0%", "+0Hz"),
            "female_prof": ("mr-IN-AarohiNeural", "-2%", "+0Hz"),
        },
        "priority": 3,
    },
    {
        "code": "bn",
        "name": "Bengali",
        "native_name": "বাংলা",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("bn-IN-BashkarNeural", "+0%", "+0Hz"),
            "female_default": ("bn-IN-TanishaaNeural", "+0%", "+0Hz"),
        },
        "priority": 4,
    },
    {
        "code": "ta",
        "name": "Tamil",
        "native_name": "தமிழ்",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("ta-IN-ValluvarNeural", "+0%", "+0Hz"),
            "female_default": ("ta-IN-PallaviNeural", "+0%", "+0Hz"),
        },
        "priority": 5,
    },
    {
        "code": "te",
        "name": "Telugu",
        "native_name": "తెలుగు",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("te-IN-MohanNeural", "+0%", "+0Hz"),
            "female_default": ("te-IN-ShrutiNeural", "+0%", "+0Hz"),
        },
        "priority": 6,
    },
    {
        "code": "kn",
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("kn-IN-GaganNeural", "+0%", "+0Hz"),
            "female_default": ("kn-IN-SapnaNeural", "+0%", "+0Hz"),
        },
        "priority": 7,
    },
    {
        "code": "ml",
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("ml-IN-MidhunNeural", "+0%", "+0Hz"),
            "female_default": ("ml-IN-SobhanaNeural", "+0%", "+0Hz"),
        },
        "priority": 8,
    },
    {
        "code": "gu",
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "group": "indian",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("gu-IN-NiranjanNeural", "+0%", "+0Hz"),
            "female_default": ("gu-IN-DhwaniNeural", "+0%", "+0Hz"),
        },
        "priority": 9,
    },
    {
        "code": "pa",
        "name": "Punjabi",
        "native_name": "ਪੰਜਾਬੀ",
        "group": "indian",
        "direction": "ltr",
        "voice_support": False,
        "note": "No native Edge neural voice installed yet; planned with external TTS provider.",
        "voices": {},
        "priority": 10,
    },
    # --- International languages (7) ---
    {
        "code": "es",
        "name": "Spanish",
        "native_name": "Español",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("es-ES-AlvaroNeural", "+0%", "+0Hz"),
            "female_default": ("es-ES-ElviraNeural", "+0%", "+0Hz"),
        },
        "priority": 11,
    },
    {
        "code": "fr",
        "name": "French",
        "native_name": "Français",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("fr-FR-YvesNeural", "+0%", "+0Hz"),
            "female_default": ("fr-FR-YvetteNeural", "+0%", "+0Hz"),
        },
        "priority": 12,
    },
    {
        "code": "de",
        "name": "German",
        "native_name": "Deutsch",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("de-DE-ChristophNeural", "+0%", "+0Hz"),
            "female_default": ("de-DE-TanjaNeural", "+0%", "+0Hz"),
        },
        "priority": 13,
    },
    {
        "code": "ar",
        "name": "Arabic",
        "native_name": "العربية",
        "group": "international",
        "direction": "rtl",
        "voice_support": True,
        "voices": {
            "male_default": ("ar-SA-HamedNeural", "+0%", "+0Hz"),
            "female_default": ("ar-SA-ZariyahNeural", "+0%", "+0Hz"),
        },
        "priority": 14,
    },
    {
        "code": "ja",
        "name": "Japanese",
        "native_name": "日本語",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("ja-JP-KeitaNeural", "+0%", "+0Hz"),
            "female_default": ("ja-JP-NanamiNeural", "+0%", "+0Hz"),
        },
        "priority": 15,
    },
    {
        "code": "zh",
        "name": "Chinese",
        "native_name": "中文",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("zh-CN-YunyangNeural", "+0%", "+0Hz"),
            "female_default": ("zh-CN-XiaoxiaoNeural", "+0%", "+0Hz"),
        },
        "priority": 16,
    },
    {
        "code": "pt",
        "name": "Portuguese",
        "native_name": "Português",
        "group": "international",
        "direction": "ltr",
        "voice_support": True,
        "voices": {
            "male_default": ("pt-BR-AntonioNeural", "+0%", "+0Hz"),
            "female_default": ("pt-BR-FranciscaNeural", "+0%", "+0Hz"),
        },
        "priority": 17,
    },
]

LANGUAGE_BY_CODE: dict[str, dict] = {lang["code"]: lang for lang in DEEPFAKE_LANGUAGES}

PRIORITY_LANGUAGES = ("en", "hi", "mr")
