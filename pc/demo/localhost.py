"""Read and write small JSON messages on this laptop."""

import http.client
import json


class LocalServiceError(RuntimeError):
    """A local service could not provide a usable reply."""


class InvalidReply(LocalServiceError):
    """The local service responded, but its payload was invalid."""


def _unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise InvalidReply("Duplicate fields in local service reply")
    return data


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
            raise InvalidReply("Local service reply exceeded 64 KB")
        # read(limit) can return partial data on EOF, even when the prefix is valid JSON.
        if response.length:
            raise InvalidReply("Incomplete local service reply")
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError) as error:
        raise InvalidReply("Invalid JSON from the local service") from error
    except (OSError, http.client.HTTPException) as error:
        raise LocalServiceError("Could not read a reply from the local service") from error
    finally:
        connection.close()
    if not isinstance(data, dict):
        raise InvalidReply("Local service did not return a JSON object")
    return response.status, data
