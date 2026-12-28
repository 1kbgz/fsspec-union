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


def test_union_forwards_terminal_target_options():
    fs = fsspec.filesystem("union", target_protocol="file", target_options={"auto_mkdir": True})

    assert fs.fs.auto_mkdir is True
    assert fs.storage_options == {"target_protocol": "file", "target_options": {"auto_mkdir": True}}


def test_union_forwards_nested_terminal_options_without_mutating_input():
    target_options = {"target_protocol": "file", "target_options": {"auto_mkdir": True}}
    fs = fsspec.filesystem("union", target_protocol="memory", target_options=target_options)

    assert len(fs.fss) == 2
    assert fs.fs.protocol == "memory"
    assert fs.fss[1].auto_mkdir is True
    assert target_options == {"target_protocol": "file", "target_options": {"auto_mkdir": True}}
    assert fs.storage_options == {"target_protocol": "memory", "target_options": target_options}


def test_union_forwards_terminal_file_options_in_a_url_chain(tmp_path):
    fs, _ = fsspec.core.url_to_fs(f"union::dir::file://{tmp_path}", file={"auto_mkdir": True})
    fs.pipe_file("nested/file", b"payload")

    assert (tmp_path / "nested" / "file").read_bytes() == b"payload"
    assert fs.storage_options["target_protocol"] == "dir"
    assert fs.storage_options["target_options"]["target_options"] == {"auto_mkdir": True}


@pytest.mark.parametrize("target_options", [[{"password": "secret"}], {("secret",): "value"}])
def test_target_option_diagnostics_hide_nested_credentials(target_options):
    cls = fsspec.get_filesystem_class("union")
    with pytest.raises((TypeError, ValueError)) as exc:
        cls.storage_options_type(target_protocol="file", target_options=target_options)
    assert "secret" not in str(exc.value)
    error_json = getattr(exc.value, "json", None)
    if callable(error_json):
        assert "secret" not in error_json()
