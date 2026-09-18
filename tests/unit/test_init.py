import actos


def test_version() -> None:
    assert actos.__version__ == "0.3.0"
    assert "__version__" in actos.__all__
    assert "types" in actos.__all__
    assert "Post" in actos.__all__
    assert "Actor" in actos.__all__


def test_new_18a_exports() -> None:
    assert "InboxPage" in actos.__all__
    assert "UNSET" in actos.__all__
    assert "UnsetSentinel" in actos.__all__
    assert hasattr(actos, "InboxPage")
