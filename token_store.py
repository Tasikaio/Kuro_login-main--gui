"""把登录结果整理并保存成签到云函数可读取的 token 文件。

文件名固定为 ``<userId>.json``。自动同步目录完全由环境变量
``KURO_TOKEN_DIR`` 提供，未配置时不自动写文件；本模块不直接访问网络。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Mapping, Optional


def get_token_dir() -> Optional[Path]:
    """返回自动同步目录；未设置 KURO_TOKEN_DIR 时返回 None。

    不猜、不写死任何某台电脑上的路径。是否自动保存由调用方根据返回值决定。
    """
    override = os.environ.get("KURO_TOKEN_DIR", "").strip()
    if not override:
        return None
    return Path(override).expanduser()


def get_program_dir() -> Path:
    """返回“当前目录”按钮的落盘位置。

    打包后是 EXE 所在目录（不受快捷方式工作目录影响）；源码运行时是项目目录。
    """
    if getattr(sys, "frozen", False) or "__compiled__" in globals():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def build_login_meta(
    *,
    token: str,
    user_id: Any,
    login_data: Optional[Mapping[str, Any]] = None,
    device_code: str,
    distinct_id: Optional[str] = None,
) -> dict:
    """组装导出的登录数据，不生成新的 deviceCode。

    deviceCode 必须传入真正用于发短信、调用 sdkLogin 的那个设备号，
    否则导出的凭据和设备信息会对不上。
    """
    if not isinstance(token, str) or not token.strip():
        raise ValueError("token 不能为空")
    if user_id is None or not str(user_id).strip():
        raise ValueError("userId 不能为空")
    if not isinstance(device_code, str) or not device_code.strip():
        raise ValueError("deviceCode 不能为空")

    game_data = login_data or {}
    return {
        "token": token.strip(),
        "userId": str(user_id).strip(),
        "roleId": game_data.get("roleId"),
        "roleName": game_data.get("roleName"),
        "serverId": game_data.get("serverId"),
        "deviceCode": device_code.strip(),
        "distinctId": distinct_id or str(uuid.uuid4()),
    }


def save_login_data(
    login_data: Mapping[str, Any], output_dir: Optional[os.PathLike | str] = None
) -> Path:
    """把登录数据写到 ``<output_dir>/<userId>.json``，并返回最终路径。

    先写同目录下的临时文件，写完后再用 os.replace 原子替换目标文件，
    避免坚果云同步到写了一半的 JSON。
    """
    payload = dict(login_data)
    token = payload.get("token")
    user_id = payload.get("userId")

    if not isinstance(token, str) or not token.strip():
        raise ValueError("登录数据缺少有效的 token")
    if user_id is None or not str(user_id).strip().isdigit():
        raise ValueError("登录数据缺少有效的数字 userId")

    user_id = str(user_id).strip()
    if output_dir is None:
        output_dir = get_token_dir()
    if output_dir is None:
        raise ValueError(
            "未配置自动同步目录：请设置环境变量 KURO_TOKEN_DIR，"
            "或点击“保存到当前目录”"
        )
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    final_path = target_dir / f"{user_id}.json"

    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=target_dir,
            prefix=f".{user_id}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            json.dump(payload, tmp_file, ensure_ascii=False, indent=4)
            tmp_file.write("\n")
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, final_path)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass

    return final_path
