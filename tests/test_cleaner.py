from ingestion.cleaner import TextCleaner
 

def test_clean():

    get_text_clean  = TextCleaner.clean_text( "Hello   World")
    print(get_text_clean)


def test_tabs():
    result = TextCleaner.clean_text("Hello\t\tWorld")
    assert result == "Hello World"


def test_leading_trailing_spaces():
    result = TextCleaner.clean_text("  Hello World  ")
    assert result == "Hello World"


def test_multiple_blank_lines():
    result = TextCleaner.clean_text(
        "First paragraph\n\n\n\nSecond paragraph"
    )
    assert result == "First paragraph\n\nSecond paragraph"