import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from token_store import (  # noqa: E402
    build_login_meta,
    get_program_dir,
    get_token_dir,
    save_login_data,
)


class BuildLoginMetaTests(unittest.TestCase):
    def test_uses_the_real_device_code_instead_of_a_new_uuid(self):
        device_code = "A" * 40
        meta = build_login_meta(
            token="fake-token",
            user_id="10069826",
            login_data={
                "roleId": "role-id",
                "roleName": "role-name",
                "serverId": "server-id",
            },
            device_code=device_code,
        )

        self.assertEqual(meta["deviceCode"], device_code)
        self.assertEqual(meta["userId"], "10069826")
        self.assertEqual(meta["roleId"], "role-id")
        self.assertEqual(meta["roleName"], "role-name")
        self.assertEqual(meta["serverId"], "server-id")
        self.assertEqual(len(meta["distinctId"]), 36)

    def test_rejects_missing_token_or_user_id_or_device_code(self):
        cases = [
            dict(token="", user_id="1", device_code="device"),
            dict(token="t", user_id="", device_code="device"),
            dict(token="t", user_id="1", device_code=""),
        ]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                build_login_meta(login_data={}, **case)


class SaveLoginDataTests(unittest.TestCase):
    def test_writes_user_id_filename_inside_utf8_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta = {
                "token": "fake-token",
                "userId": "10124474",
                "roleName": "测试角色",
                "deviceCode": "B" * 40,
                "distinctId": "fake-distinct-id",
            }
            saved = save_login_data(meta, output_dir=Path(tmp) / "nested")

            self.assertEqual(saved.name, "10124474.json")
            self.assertEqual(saved.parent, Path(tmp) / "nested")
            text = saved.read_text(encoding="utf-8")
            self.assertIn("测试角色", text)
            self.assertEqual(json.loads(text), meta)
            self.assertEqual(list(saved.parent.iterdir()), [saved])

    def test_overwrites_same_account_and_leaves_other_accounts_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = {"token": "old", "userId": "10069826"}
            other = {"token": "other-account", "userId": "10124474"}
            save_login_data(first, output_dir=tmp)
            other_path = save_login_data(other, output_dir=tmp)

            saved = save_login_data(
                {"token": "new", "userId": "10069826"}, output_dir=tmp
            )

            self.assertEqual(saved.name, "10069826.json")
            self.assertEqual(
                json.loads(saved.read_text(encoding="utf-8"))["token"], "new"
            )
            self.assertEqual(
                json.loads(other_path.read_text(encoding="utf-8")), other
            )
            self.assertEqual(
                sorted(p.name for p in Path(tmp).iterdir()),
                ["10069826.json", "10124474.json"],
            )

    def test_rejects_invalid_payload_and_path_traversal(self):
        bad_payloads = [
            {"userId": "10069826"},
            {"token": "", "userId": "10069826"},
            {"token": "t", "userId": "../evil"},
            {"token": "t", "userId": "10069/826"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for payload in bad_payloads:
                with self.subTest(payload=payload), self.assertRaises(ValueError):
                    save_login_data(payload, output_dir=tmp)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_token_dir_can_be_overridden_by_environment_variable(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict("os.environ", {"KURO_TOKEN_DIR": tmp}):
                self.assertEqual(get_token_dir(), Path(tmp))

    def test_token_dir_is_none_when_environment_variable_is_not_set(self):
        with patch.dict("os.environ", {"KURO_TOKEN_DIR": ""}):
            self.assertIsNone(get_token_dir())

    def test_auto_save_without_configured_dir_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict("os.environ", {"KURO_TOKEN_DIR": ""}):
                with self.assertRaisesRegex(ValueError, "KURO_TOKEN_DIR"):
                    save_login_data(
                        {"token": "fake-token", "userId": "10069826"},
                        output_dir=None,
                    )
                # 没有配置目录时，也不能偷偷写到当前目录。
                self.assertEqual(list(Path(tmp).iterdir()), [])
                self.assertIsNone(get_token_dir())

    def test_program_dir_in_source_mode_is_project_directory(self):
        self.assertEqual(
            get_program_dir(), Path(__file__).resolve().parents[1]
        )


if __name__ == "__main__":
    unittest.main()
