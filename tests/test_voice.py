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
