from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            'success': False,
            'error': {
                'code':    response.status_code,
                'message': _flatten_errors(response.data),
            }
        }
    return response


def _flatten_errors(data):
    if isinstance(data, dict):
        msgs = []
        for key, val in data.items():
            if key in ('detail', 'non_field_errors'):
                msgs.append(str(val[0]) if isinstance(val, list) else str(val))
            else:
                msgs.append(f"{key}: {val[0] if isinstance(val, list) else val}")
        return ' | '.join(msgs)
    if isinstance(data, list):
        return str(data[0])
    return str(data)
