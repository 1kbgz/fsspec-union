from dataclasses import is_dataclass

import fsspec
import pytest


def test_storage_options_keep_the_live_target_and_forward_nested_options():
    cls = fsspec.get_filesystem_class("union")
    target = fsspec.filesystem("memory")
    assert is_dataclass(cls.storage_options_type)
    assert cls.storage_options_type(fs=target).fs is target
    target_options = {"target_protocol": "memory", "target_options": {"skip_instance_cache": True}}
    assert cls.storage_options_type(target_protocol="union", target_options=target_options).target_options == target_options


def test_target_protocol_is_not_coerced():
    cls = fsspec.get_filesystem_class("union")
    with pytest.raises((TypeError, ValueError), match="target_protocol"):
        cls(target_protocol=123)


def test_union_does_not_pop_a_caller_owned_nested_options_dict():
    cls = fsspec.get_filesystem_class("union")
    target_options = {"target_protocol": "memory", "target_options": {}}
    fs = cls(target_protocol="memory", target_options=target_options)
    assert len(fs.fss) == 2
    assert target_options == {"target_protocol": "memory", "target_options": {}}


def test_target_option_diagnostics_hide_nested_credentials():
    cls = fsspec.get_filesystem_class("union")
    with pytest.raises((TypeError, ValueError)) as exc:
        cls.storage_options_type(target_protocol="file", target_options=[{"password": "secret"}])
    assert "secret" not in str(exc.value)
    error_json = getattr(exc.value, "json", None)
    if callable(error_json):
        assert "secret" not in error_json()
