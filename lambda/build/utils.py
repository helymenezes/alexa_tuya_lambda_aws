import logging
import os
from dataclasses import dataclass
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

try:
    from tuya_iot import TuyaOpenAPI as TuyaIotOpenAPI
except ImportError:
    TuyaIotOpenAPI = None

try:
    from tuya_connector import TuyaOpenAPI as TuyaConnectorOpenAPI
except ImportError:
    TuyaConnectorOpenAPI = None


logger = logging.getLogger(__name__)


def create_presigned_url(object_name):
    """Generate a presigned URL to share an S3 object with a capped expiration of 60 seconds

    :param object_name: string
    :return: Presigned URL as string. If error, returns None.
    """
    s3_client = boto3.client('s3',
                             region_name=os.environ.get('S3_PERSISTENCE_REGION'),
                             config=boto3.session.Config(signature_version='s3v4',s3={'addressing_style': 'path'}))
    try:
        bucket_name = os.environ.get('S3_PERSISTENCE_BUCKET')
        response = s3_client.generate_presigned_url('get_object',
                                                    Params={'Bucket': bucket_name,
                                                            'Key': object_name},
                                                    ExpiresIn=60*1)
    except ClientError as e:
        logging.error(e)
        return None

    # The response contains the presigned URL
    return response


class TuyaIntegrationError(RuntimeError):
    """Raised when a Tuya request cannot be completed."""


@dataclass(frozen=True)
class TuyaConfig:
    endpoint: str
    access_id: str
    access_secret: str
    username: str
    password: str
    country_code: str
    schema: str
    device_id: str
    power_code: str
    home_id: str
    scene_id: str
    scene_name: str


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise TuyaIntegrationError(f"Missing required environment variable: {name}")
    return value


def load_tuya_config(require_device: bool = True) -> TuyaConfig:
    endpoint = os.environ.get("TUYA_ENDPOINT", "").strip() or "https://openapi.tuyaus.com"
    access_id = _required_env("TUYA_ACCESS_ID")
    access_secret = _required_env("TUYA_ACCESS_SECRET")

    config = TuyaConfig(
        endpoint=endpoint,
        access_id=access_id,
        access_secret=access_secret,
        username=os.environ.get("TUYA_USERNAME", "").strip(),
        password=os.environ.get("TUYA_PASSWORD", "").strip(),
        country_code=os.environ.get("TUYA_COUNTRY_CODE", "").strip(),
        schema=os.environ.get("TUYA_SCHEMA", "").strip(),
        device_id=os.environ.get("TUYA_DEVICE_ID", "").strip(),
        power_code=os.environ.get("TUYA_POWER_CODE", "").strip() or "switch_led",
        home_id=os.environ.get("TUYA_HOME_ID", "").strip(),
        scene_id=os.environ.get("TUYA_SCENE_ID", "").strip(),
        scene_name=os.environ.get("TUYA_SCENE_NAME", "").strip(),
    )

    if require_device and not config.device_id:
        raise TuyaIntegrationError("Missing required environment variable: TUYA_DEVICE_ID")

    return config


def _response_ok(response: Any) -> bool:
    return isinstance(response, dict) and response.get("success") is True


def _format_error(response: Any) -> str:
    if isinstance(response, dict):
        code = response.get("code", "unknown")
        msg = response.get("msg", "no message")
        return f"code={code}, msg={msg}"
    return str(response)


def _connect_api(api: Any, config: TuyaConfig) -> None:
    if config.username and config.password:
        response = api.connect(
            config.username,
            config.password,
            config.country_code,
            config.schema,
        )
    else:
        response = api.connect()

    if not _response_ok(response):
        raise TuyaIntegrationError(f"Tuya auth failed: {_format_error(response)}")


def _connect_tuya_iot_api(config: TuyaConfig) -> Any:
    if TuyaIotOpenAPI is None:
        raise TuyaIntegrationError("tuya-iot-py-sdk is not available in the Lambda package")

    api = TuyaIotOpenAPI(config.endpoint, config.access_id, config.access_secret)
    _connect_api(api, config)
    return api


def _connect_tuya_connector_api(config: TuyaConfig) -> Any:
    if TuyaConnectorOpenAPI is None:
        raise TuyaIntegrationError("tuya-connector-python is not available in the Lambda package")

    api = TuyaConnectorOpenAPI(config.endpoint, config.access_id, config.access_secret)
    _connect_api(api, config)
    return api


def _send_power_command(api: Any, device_id: str, power_code: str, turn_on: bool) -> dict[str, Any]:
    payload = {"commands": [{"code": power_code, "value": bool(turn_on)}]}
    errors = []
    paths = (
        f"/v1.0/devices/{device_id}/commands",
        f"/v1.0/iot-03/devices/{device_id}/commands",
    )

    for path in paths:
        response = api.post(path, payload)
        if _response_ok(response):
            return response
        errors.append(f"{path}: {_format_error(response)}")

    raise TuyaIntegrationError("; ".join(errors))


def set_light_power(turn_on: bool, device_id: Optional[str] = None, power_code: Optional[str] = None) -> dict[str, Any]:
    config = load_tuya_config(require_device=True)
    target_device_id = device_id or config.device_id
    target_power_code = power_code or config.power_code
    errors = []

    if not target_device_id:
        raise TuyaIntegrationError("No Tuya device id provided")

    try:
        iot_api = _connect_tuya_iot_api(config)
        response = _send_power_command(iot_api, target_device_id, target_power_code, turn_on)
        return {
            "success": True,
            "provider": "tuya_iot",
            "device_id": target_device_id,
            "power": bool(turn_on),
            "raw": response,
        }
    except Exception as exc:  # noqa: BLE001
        errors.append(f"tuya_iot failed: {exc}")
        logger.warning("tuya_iot command failed", exc_info=True)

    try:
        connector_api = _connect_tuya_connector_api(config)
        response = _send_power_command(connector_api, target_device_id, target_power_code, turn_on)
        return {
            "success": True,
            "provider": "tuya_connector",
            "device_id": target_device_id,
            "power": bool(turn_on),
            "raw": response,
        }
    except Exception as exc:  # noqa: BLE001
        errors.append(f"tuya_connector failed: {exc}")
        logger.warning("tuya_connector command failed", exc_info=True)

    raise TuyaIntegrationError("Unable to control device: " + " | ".join(errors))


def turn_light_on(device_id: Optional[str] = None, power_code: Optional[str] = None) -> dict[str, Any]:
    return set_light_power(True, device_id=device_id, power_code=power_code)


def turn_light_off(device_id: Optional[str] = None, power_code: Optional[str] = None) -> dict[str, Any]:
    return set_light_power(False, device_id=device_id, power_code=power_code)


def _find_scene(api: Any, scene_id: str, scene_name: str, home_id: str) -> tuple[str, str]:
    target_id = scene_id.strip()
    target_name = scene_name.strip().lower()

    home_ids = []
    if home_id:
        home_ids = [home_id]
    else:
        token_info = getattr(api, "token_info", None)
        uid = getattr(token_info, "uid", "")
        if not uid:
            raise TuyaIntegrationError(
                "Cannot discover homes without UID. Set TUYA_HOME_ID together with TUYA_SCENE_ID."
            )

        homes_response = api.get(f"/v1.0/users/{uid}/homes")
        if not _response_ok(homes_response):
            raise TuyaIntegrationError(
                f"Failed to list homes: {_format_error(homes_response)}"
            )
        home_ids = [str(home.get("home_id")) for home in homes_response.get("result", []) if home.get("home_id")]

    for current_home_id in home_ids:
        scenes_response = api.get(f"/v1.0/homes/{current_home_id}/scenes")
        if not _response_ok(scenes_response):
            continue

        for scene in scenes_response.get("result", []):
            current_scene_id = str(scene.get("scene_id") or scene.get("id") or "")
            current_scene_name = str(scene.get("name") or "").strip().lower()
            id_match = bool(target_id and current_scene_id == target_id)
            name_match = bool(target_name and current_scene_name == target_name)
            if id_match or name_match:
                return str(current_home_id), current_scene_id

    raise TuyaIntegrationError(
        "Scene not found. Configure TUYA_SCENE_ID/TUYA_HOME_ID or TUYA_SCENE_NAME."
    )


def trigger_tap_to_run(
    scene_id: Optional[str] = None,
    home_id: Optional[str] = None,
    scene_name: Optional[str] = None,
) -> dict[str, Any]:
    config = load_tuya_config(require_device=False)
    target_scene_id = (scene_id or config.scene_id).strip()
    target_home_id = (home_id or config.home_id).strip()
    target_scene_name = (scene_name or config.scene_name).strip()

    if not target_scene_id and not target_scene_name:
        raise TuyaIntegrationError(
            "Provide scene_id/scene_name or set TUYA_SCENE_ID or TUYA_SCENE_NAME."
        )

    api = _connect_tuya_iot_api(config)

    if target_home_id and target_scene_id:
        direct_response = api.post(
            f"/v1.0/homes/{target_home_id}/scenes/{target_scene_id}/trigger"
        )
        if _response_ok(direct_response):
            return {
                "success": True,
                "provider": "tuya_iot",
                "home_id": target_home_id,
                "scene_id": target_scene_id,
                "raw": direct_response,
            }
        logger.warning(
            "Direct Tap-to-Run trigger failed: %s",
            _format_error(direct_response),
        )

    resolved_home_id, resolved_scene_id = _find_scene(
        api=api,
        scene_id=target_scene_id,
        scene_name=target_scene_name,
        home_id=target_home_id,
    )

    response = api.post(f"/v1.0/homes/{resolved_home_id}/scenes/{resolved_scene_id}/trigger")
    if not _response_ok(response):
        raise TuyaIntegrationError(f"Tap-to-Run trigger failed: {_format_error(response)}")

    return {
        "success": True,
        "provider": "tuya_iot",
        "home_id": resolved_home_id,
        "scene_id": resolved_scene_id,
        "raw": response,
    }
