#!/usr/bin/env python3
"""
Lista dispositivos e cenas Tuya para facilitar manutencao da skill Alexa.

Uso rapido (na raiz do projeto):
  python lambda/list_devices.py
  python lambda/list_devices.py --format table
  python lambda/list_devices.py --home-id 257898451 --format json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tuya_connector import TuyaOpenAPI


def load_dotenv(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.exists():
        return data

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip()
    return data


def first_value(env: dict[str, str], *keys: str, default: str = "") -> str:
    for key in keys:
        value = env.get(key, "").strip()
        if value:
            return value
    return default


def to_status_map(status: Any) -> dict[str, Any]:
    if isinstance(status, dict):
        return status
    if isinstance(status, list):
        out: dict[str, Any] = {}
        for item in status:
            if isinstance(item, dict) and "code" in item:
                out[str(item["code"])] = item.get("value")
        return out
    return {}


def fail(message: str, payload: dict[str, Any] | None = None, code: int = 1) -> int:
    err = {"ok": False, "message": message}
    if payload is not None:
        err["payload"] = payload
    print(json.dumps(err, ensure_ascii=False, indent=2))
    return code


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lista dispositivos/cenas Tuya.")
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Arquivo .env (padrao: .env na raiz do projeto).",
    )
    parser.add_argument("--endpoint", default="", help="Override do endpoint Tuya.")
    parser.add_argument("--access-id", default="", help="Override do Access ID.")
    parser.add_argument("--access-secret", default="", help="Override do Access Secret.")
    parser.add_argument("--home-id", default="", help="Home/Space ID para listar devices/scenes.")
    parser.add_argument("--device-id", default="", help="Device ID para consulta direta.")
    parser.add_argument(
        "--format",
        choices=["json", "table"],
        default="json",
        help="Formato de saida.",
    )
    return parser.parse_args()


def print_table(result: dict[str, Any]) -> None:
    print(f"OK: {result['ok']}")
    print(f"HOME_ID: {result.get('home_id', '-')}")
    print(f"DEVICES: {result.get('device_count', 0)}")
    print(f"SCENES: {result.get('scene_count', 0)}")
    print("")

    devices = result.get("devices", [])
    if devices:
        print("Dispositivos:")
        for idx, dev in enumerate(devices, start=1):
            print(
                f"{idx}. {dev.get('name')} | id={dev.get('id')} | "
                f"category={dev.get('category')} | online={dev.get('online')}"
            )
            status = dev.get("status", {})
            if status:
                for key, value in status.items():
                    print(f"   - {key}: {value}")
        print("")

    scenes = result.get("scenes", [])
    if scenes:
        print("Cenas:")
        for idx, scene in enumerate(scenes, start=1):
            print(f"{idx}. {scene.get('name')} | scene_id={scene.get('scene_id')}")


def main() -> int:
    args = parse_args()
    env = load_dotenv(Path(args.env_file))

    endpoint = args.endpoint or first_value(
        env, "TUYA_ENDPOINT", "TUYA_API_ENDPOINT", "ENDPOINT", default="https://openapi.tuyaus.com"
    )
    access_id = args.access_id or first_value(env, "TUYA_ACCESS_ID", "ACCESS_ID")
    access_secret = args.access_secret or first_value(
        env, "TUYA_ACCESS_SECRET", "TUYA_ACCESS_KEY", "ACCESS_KEY"
    )

    if not access_id or not access_secret:
        return fail(
            "Credenciais ausentes. Configure TUYA_ACCESS_ID e TUYA_ACCESS_SECRET no .env.",
            code=2,
        )

    home_id = args.home_id or first_value(env, "TUYA_HOME_ID", "TUYA_SPACE_ID")
    device_id = args.device_id or first_value(env, "TUYA_DEVICE_ID", "DEVICE_ID")

    api = TuyaOpenAPI(endpoint, access_id, access_secret)
    connect_response = api.connect()
    if not connect_response.get("success"):
        return fail("Falha ao autenticar na Tuya.", connect_response, code=3)

    result: dict[str, Any] = {"ok": True, "endpoint": endpoint}

    if home_id:
        devices_response = api.get(f"/v1.0/homes/{home_id}/devices")
        scenes_response = api.get(f"/v1.0/homes/{home_id}/scenes")

        if not devices_response.get("success"):
            return fail(
                "Falha ao listar dispositivos do home. Verifique TUYA_HOME_ID/TUYA_SPACE_ID.",
                devices_response,
                code=4,
            )

        devices = []
        for item in devices_response.get("result", []):
            devices.append(
                {
                    "name": item.get("name") or item.get("custom_name") or "(sem nome)",
                    "id": item.get("id"),
                    "category": item.get("category"),
                    "online": item.get("online"),
                    "status": to_status_map(item.get("status")),
                }
            )

        scenes = []
        if scenes_response.get("success"):
            for item in scenes_response.get("result", []):
                scenes.append(
                    {
                        "name": item.get("name"),
                        "scene_id": item.get("scene_id") or item.get("id"),
                    }
                )

        result.update(
            {
                "home_id": str(home_id),
                "device_count": len(devices),
                "devices": devices,
                "scene_count": len(scenes),
                "scenes": scenes,
            }
        )
    elif device_id:
        device_response = api.get(f"/v1.0/devices/{device_id}")
        status_response = api.get(f"/v1.0/devices/{device_id}/status")

        if not device_response.get("success"):
            return fail("Falha ao consultar device_id informado.", device_response, code=5)

        item = device_response.get("result", {})
        devices = [
            {
                "name": item.get("name") or item.get("custom_name") or "(sem nome)",
                "id": item.get("id"),
                "category": item.get("category"),
                "online": item.get("online"),
                "status": to_status_map(status_response.get("result", [])),
            }
        ]
        result.update({"home_id": None, "device_count": 1, "devices": devices, "scene_count": 0, "scenes": []})
    else:
        return fail(
            "Informe TUYA_HOME_ID/TUYA_SPACE_ID no .env (ou --home-id). Opcionalmente use --device-id.",
            code=6,
        )

    if args.format == "table":
        print_table(result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
