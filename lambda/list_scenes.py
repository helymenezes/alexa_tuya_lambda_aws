#!/usr/bin/env python3
"""
Lista cenas Tuya por home_id para facilitar o uso do RunTapToRunIntent.

Uso rapido (na raiz do projeto):
  python lambda/list_scenes.py
  python lambda/list_scenes.py --format table
  python lambda/list_scenes.py --home-id 257898451 --contains luz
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


def fail(message: str, payload: dict[str, Any] | None = None, code: int = 1) -> int:
    err = {"ok": False, "message": message}
    if payload is not None:
        err["payload"] = payload
    print(json.dumps(err, ensure_ascii=False, indent=2))
    return code


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lista cenas Tuya por home_id.")
    parser.add_argument("--env-file", default=".env", help="Arquivo .env (padrao: .env).")
    parser.add_argument("--endpoint", default="", help="Override do endpoint Tuya.")
    parser.add_argument("--access-id", default="", help="Override do Access ID.")
    parser.add_argument("--access-secret", default="", help="Override do Access Secret.")
    parser.add_argument("--home-id", default="", help="Home/Space ID para listar cenas.")
    parser.add_argument(
        "--contains",
        default="",
        help="Filtro por nome da cena (case-insensitive), ex.: --contains luz",
    )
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
    print(f"SCENES: {result.get('scene_count', 0)}")
    print("")

    scenes = result.get("scenes", [])
    if not scenes:
        print("Nenhuma cena encontrada.")
        return

    for idx, scene in enumerate(scenes, start=1):
        print(
            f"{idx}. {scene.get('name')} | scene_id={scene.get('scene_id')} "
            f"| enabled={scene.get('enabled')} | background={scene.get('background')}"
        )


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
    home_id = args.home_id or first_value(env, "TUYA_HOME_ID", "TUYA_SPACE_ID")
    contains = args.contains.strip().lower()

    if not access_id or not access_secret:
        return fail(
            "Credenciais ausentes. Configure TUYA_ACCESS_ID e TUYA_ACCESS_SECRET no .env.",
            code=2,
        )
    if not home_id:
        return fail(
            "home_id ausente. Configure TUYA_HOME_ID/TUYA_SPACE_ID no .env ou use --home-id.",
            code=3,
        )

    api = TuyaOpenAPI(endpoint, access_id, access_secret)
    connect_response = api.connect()
    if not connect_response.get("success"):
        return fail("Falha ao autenticar na Tuya.", connect_response, code=4)

    scenes_response = api.get(f"/v1.0/homes/{home_id}/scenes")
    if not scenes_response.get("success"):
        return fail("Falha ao listar cenas do home.", scenes_response, code=5)

    scenes = []
    for item in scenes_response.get("result", []):
        name = str(item.get("name") or "").strip()
        if contains and contains not in name.lower():
            continue
        scenes.append(
            {
                "name": name or "(sem nome)",
                "scene_id": item.get("scene_id") or item.get("id"),
                "enabled": item.get("enabled"),
                "background": item.get("background"),
                "raw": item,
            }
        )

    result = {
        "ok": True,
        "endpoint": endpoint,
        "home_id": str(home_id),
        "scene_count": len(scenes),
        "scenes": scenes,
    }

    if args.format == "table":
        print_table(result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
