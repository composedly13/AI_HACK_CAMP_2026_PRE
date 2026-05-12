from backend.config.redis import redis_client
from backend.config.redis_streams import CSI_STREAM_NAME

last_id = "$"

while True:
    messages = redis_client.xread(
        streams={CSI_STREAM_NAME: last_id},
        count=1,
        block=5000,
    )

    if not messages:
        continue

    for stream_name, stream_messages in messages:
        for message_id, fields in stream_messages:
            print(message_id)
            print(fields)

            last_id = message_id
