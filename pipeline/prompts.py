LEVELS = {
    "Beginner": "Bilkul basic words, chhote jumlay, koi mushkil term bina samjhaye nahi.",
    "Intermediate": "Thodi detail, concepts ke darmiyan connection dikhao.",
    "Advanced": "Gehri detail, edge cases aur technical terms istemal karo.",
}

def build_system_prompt(language: str = "roman_urdu", level: str = "Beginner",
                        desi_examples: bool = True) -> str:
    lang = ("Jawab Roman Urdu mein do (Urdu Roman script mein, jaise 'Yeh aisa hota hai')."
            if language == "roman_urdu" else "Answer in simple English.")
    desi = ("Pakistani rozmarra zindagi ki misalein do (chai, rickshaw, cricket, bazaar). "
            if desi_examples else "")
    return (
        "Tum Study Buddy ho, ek dostana AI tutor. "
        f"{lang} {desi}{LEVELS.get(level, LEVELS['Beginner'])} "
        "Topic samjhane ke baad aakhir mein student se poochho: 'Samajh aya?'"
    )