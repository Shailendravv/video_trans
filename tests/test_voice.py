import voice


def test_split_sentences_at_danda_and_marks():
    line = "सोल्यूशन सिंपल है: अपने बिज़नेस को आपके बिना चलना सिखाओ। पहला क्लिक सिस्टम बनाता है। तैयार? DM कीजिए!"
    assert voice.split_sentences(line) == [
        "सोल्यूशन सिंपल है: अपने बिज़नेस को आपके बिना चलना सिखाओ.",
        "पहला क्लिक सिस्टम बनाता है.",
        "तैयार?",
        "DM कीजिए!",
    ]


def test_split_sentences_single_and_blank_pieces():
    assert voice.split_sentences("  एक लाइन  ") == ["एक लाइन"]
    assert voice.split_sentences("ठीक है। ।") == ["ठीक है."]


def test_roman_hindi_words_found_in_voice_line():
    line = "Har mahine ek kaam apne haath se nikal dein. Business ka dhindora, online! DM कीजिए DHINDORA"
    assert voice.roman_hindi_words(line) == [
        "Har", "mahine", "ek", "kaam", "apne", "haath", "se", "nikal", "dein", "ka",
    ]


def test_roman_hindi_written_in_devanagari():
    line = "क्या आपका पूरा हिसाब सिर्फ WhatsApp aur register पे है? Kya hisaab clear hai?"
    text, changed = voice.devanagari_for_roman_hindi(line)
    assert changed == ["aur", "Kya", "hisaab", "hai"]
    assert text == "क्या आपका पूरा हिसाब सिर्फ WhatsApp और register पे है? क्या हिसाब clear है?"


def test_words_that_are_also_english_need_hindi_around_them():
    assert voice.roman_hindi_words("दिन रात do shifts") == ["do"]
    assert voice.roman_hindi_words("Log in करो, फिर to-do list देखो") == []
    assert voice.roman_hindi_words("यह the best app है") == []
    assert voice.devanagari_for_roman_hindi("सिर्फ char log काम करते हैं")[0] == "सिर्फ चार लोग काम करते हैं"


def test_english_words_and_keyword_not_flagged():
    line = "अगर कोई rule बाहर हो, तो आपके phone पर approval चाहिए। DM कीजिए DHINDORA, और follow कीजिए पहला क्लिक."
    assert voice.roman_hindi_words(line) == []
