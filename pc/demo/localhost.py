"""Read and write small JSON messages on this laptop."""

import http.client
import json


class LocalServiceError(RuntimeError):
    """A local service could not provide a usable reply."""


def request_json(port, path, payload=None, *, timeout=1.0):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        if payload is None:
            connection.request("GET", path)
        else:
            connection.request(
                "POST", path, json.dumps(payload), {"Content-Type": "application/json"}
            )
        response = connection.getresponse()
        body = response.read(65537)
        if len(body) > 65536:
            raise LocalServiceError("Local service reply exceeded 64 KB")
        data = json.loads(body)
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise LocalServiceError("Could not read a reply from the local service") from error
    finally:
        connection.close()
    if not isinstance(data, dict):
        raise LocalServiceError("Local service did not return a JSON object")
    return response.status, data
