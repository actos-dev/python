import actos


def test_version() -> None:
    assert actos.__version__ == "0.1.0"
    assert actos.__all__ == ["__version__"]
