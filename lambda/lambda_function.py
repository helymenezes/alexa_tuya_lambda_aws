# -*- coding: utf-8 -*-

import json
import logging

import ask_sdk_core.utils as ask_utils
from ask_sdk_core.dispatch_components import AbstractExceptionHandler
from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_model import Response

from utils import TuyaIntegrationError, trigger_tap_to_run, turn_light_off, turn_light_on

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def _respond(handler_input: HandlerInput, speak_output: str, reprompt: bool = False) -> Response:
    response_builder = handler_input.response_builder.speak(speak_output)
    if reprompt:
        response_builder.ask(speak_output)
    return response_builder.response


class LaunchRequestHandler(AbstractRequestHandler):
    """Handler for Skill Launch."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = (
            "Bem vindo ao Butss. Voce pode dizer: acender a luz, apagar a luz, "
            "ou executar a cena."
        )
        return _respond(handler_input, speak_output, reprompt=True)


class TurnOnLightIntentHandler(AbstractRequestHandler):
    """Handler for turning the Tuya light on."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("TurnOnLightIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        try:
            result = turn_light_on()
            logger.info("TurnOnLightIntent success: %s", result)
            speak_output = "Pronto, a luz foi acesa."
        except TuyaIntegrationError as exc:
            logger.error("TurnOnLightIntent failed: %s", exc, exc_info=True)
            speak_output = (
                "Nao consegui acender a luz agora. Verifique as credenciais Tuya "
                "e tente novamente."
            )
        return _respond(handler_input, speak_output)


class TurnOffLightIntentHandler(AbstractRequestHandler):
    """Handler for turning the Tuya light off."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("TurnOffLightIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        try:
            result = turn_light_off()
            logger.info("TurnOffLightIntent success: %s", result)
            speak_output = "Feito, a luz foi apagada."
        except TuyaIntegrationError as exc:
            logger.error("TurnOffLightIntent failed: %s", exc, exc_info=True)
            speak_output = (
                "Nao consegui apagar a luz agora. Verifique as credenciais Tuya "
                "e tente novamente."
            )
        return _respond(handler_input, speak_output)


class RunTapToRunIntentHandler(AbstractRequestHandler):
    """Handler for triggering a Tuya Tap-to-Run scene."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("RunTapToRunIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        scene_name = ask_utils.get_slot_value(handler_input, "sceneName")

        try:
            result = trigger_tap_to_run(scene_name=scene_name)
            logger.info("RunTapToRunIntent success: %s", result)
            speak_output = "Cena executada com sucesso."
        except TuyaIntegrationError as exc:
            logger.error("RunTapToRunIntent failed: %s", exc, exc_info=True)
            speak_output = (
                "Nao consegui executar a cena Tap to Run. Confirme o scene id, "
                "home id e as credenciais Tuya."
            )
        return _respond(handler_input, speak_output)


class HelloWorldIntentHandler(AbstractRequestHandler):
    """Compatibility handler kept from the initial template."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("HelloWorldIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = "Ola! Eu tambem consigo acender e apagar sua luz Tuya."
        return _respond(handler_input, speak_output)


class HelpIntentHandler(AbstractRequestHandler):
    """Handler for Help Intent."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = (
            "Voce pode falar: acender a luz, apagar a luz, ou executar a cena."
        )
        return _respond(handler_input, speak_output, reprompt=True)


class CancelOrStopIntentHandler(AbstractRequestHandler):
    """Single handler for Cancel and Stop Intent."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return (
            ask_utils.is_intent_name("AMAZON.CancelIntent")(handler_input)
            or ask_utils.is_intent_name("AMAZON.StopIntent")(handler_input)
        )

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = "Ate logo."
        return _respond(handler_input, speak_output)


class FallbackIntentHandler(AbstractRequestHandler):
    """Handler for unknown intents."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = (
            "Nao entendi. Voce pode dizer: acender a luz, apagar a luz, "
            "ou executar a cena."
        )
        return _respond(handler_input, speak_output, reprompt=True)


class SessionEndedRequestHandler(AbstractRequestHandler):
    """Handler for Session End."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        return handler_input.response_builder.response


class IntentReflectorHandler(AbstractRequestHandler):
    """Reflector used in interaction model debugging."""

    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("IntentRequest")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        intent_name = ask_utils.get_intent_name(handler_input)
        speak_output = "Voce acionou a intencao " + intent_name + "."
        return _respond(handler_input, speak_output)


class CatchAllExceptionHandler(AbstractExceptionHandler):
    """Generic error handling."""

    def can_handle(self, handler_input, exception):
        # type: (HandlerInput, Exception) -> bool
        return True

    def handle(self, handler_input, exception):
        # type: (HandlerInput, Exception) -> Response
        logger.error(exception, exc_info=True)
        speak_output = "Ocorreu um erro. Tente novamente."
        return _respond(handler_input, speak_output, reprompt=True)


sb = SkillBuilder()

sb.add_request_handler(LaunchRequestHandler())
sb.add_request_handler(TurnOnLightIntentHandler())
sb.add_request_handler(TurnOffLightIntentHandler())
sb.add_request_handler(RunTapToRunIntentHandler())
sb.add_request_handler(HelloWorldIntentHandler())
sb.add_request_handler(HelpIntentHandler())
sb.add_request_handler(CancelOrStopIntentHandler())
sb.add_request_handler(FallbackIntentHandler())
sb.add_request_handler(SessionEndedRequestHandler())
sb.add_request_handler(IntentReflectorHandler())

sb.add_exception_handler(CatchAllExceptionHandler())

_sdk_lambda_handler = sb.lambda_handler()


def _simple_response(message: str) -> dict:
    return {
        "version": "1.0",
        "sessionAttributes": {},
        "response": {
            "outputSpeech": {"type": "SSML", "ssml": f"<speak>{message}</speak>"},
            "reprompt": {"outputSpeech": {"type": "SSML", "ssml": f"<speak>{message}</speak>"}},
            "shouldEndSession": False,
        },
    }


def _normalize_event(event):
    if isinstance(event, str):
        try:
            event = json.loads(event)
        except Exception:  # noqa: BLE001
            return None

    if not isinstance(event, dict):
        return None

    if isinstance(event.get("request"), dict):
        return event

    # Support API Gateway style payloads where Alexa envelope is inside body.
    body = event.get("body")
    if isinstance(body, str):
        try:
            parsed = json.loads(body)
            if isinstance(parsed, dict) and isinstance(parsed.get("request"), dict):
                return parsed
        except Exception:  # noqa: BLE001
            return None

    return None


def lambda_handler(event, context):
    normalized_event = _normalize_event(event)
    if normalized_event is None:
        logger.error("Invalid event format for Alexa Skill: %s", event)
        return _simple_response(
            "Evento de teste invalido. Use um JSON de LaunchRequest da Alexa."
        )

    return _sdk_lambda_handler(normalized_event, context)
