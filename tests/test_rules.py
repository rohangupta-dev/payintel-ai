import pytest

from payintel_ai.rules import is_failed

def test_failed_status_is_failed():
    assert is_failed("FAILED") is True

def test_success_status_is_not_failed():
    assert is_failed("SUCCESS") is False

def test_lowercase_failed():
    assert is_failed("failed") is True

def test_lowercase_failed_with_space():
    assert is_failed("Failed ") is True;

def test_none_status():
    assert is_failed(None) is False

def test_none_status_is_rejected():
    with pytest.raises(ValueError):
        is_failed(None)