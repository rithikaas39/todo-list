from slugify import slugify


def test_slugify_normalizes_unicode():
    assert slugify("Crème brûlée") == "creme-brulee"


def test_slugify_empty_string():
    assert slugify("") == ""


def test_slugify_collapses_repeated_spaces():
    assert slugify("hello   world") == "hello-world"


def test_slugify_replaces_and_trims_punctuation():
    assert slugify("  Hello, world!  ") == "hello-world"
