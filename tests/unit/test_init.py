import actos


def test_version() -> None:
    assert actos.__version__ == "0.1.0"
    assert "__version__" in actos.__all__
    assert "types" in actos.__all__
    assert "Post" in actos.__all__
    assert "Actor" in actos.__all__
