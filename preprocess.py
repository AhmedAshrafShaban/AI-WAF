"""preprocess.py - the ONE cleaning function, used by both training and the app (so they always match)."""
import urllib.parse


def clean_text(text):
    # URL-decode (%27 -> '), trim spaces, lowercase
    return urllib.parse.unquote_plus(str(text)).strip().lower()
