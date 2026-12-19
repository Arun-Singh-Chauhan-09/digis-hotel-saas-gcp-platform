"""Move messages from the dead-letter subscription back onto the main topic.

Used at the end of drill 01, once the PMS is healthy again:
    python3 -m app.replay --max 500
"""

import argparse
import os

from google.cloud import pubsub_v1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=100)
    args = parser.parse_args()

    project = os.environ.get("PUBSUB_PROJECT", "local-project")
    topic = os.environ.get("PUBSUB_TOPIC", "pms-events")
    dlq_sub = os.environ.get("PUBSUB_DLQ_SUBSCRIPTION", "pms-events-dlq-sub")

    subscriber, publisher = pubsub_v1.SubscriberClient(), pubsub_v1.PublisherClient()
    sub_path = subscriber.subscription_path(project, dlq_sub)
    topic_path = publisher.topic_path(project, topic)
    moved = 0
    while moved < args.max:
        resp = subscriber.pull(
            subscription=sub_path, max_messages=min(50, args.max - moved), timeout=10
        )
        if not resp.received_messages:
            break
        for rm in resp.received_messages:
            publisher.publish(topic_path, rm.message.data, replayed="true").result(timeout=10)
        subscriber.acknowledge(
            subscription=sub_path, ack_ids=[rm.ack_id for rm in resp.received_messages]
        )
        moved += len(resp.received_messages)
    print(f"replayed {moved} message(s) from {dlq_sub} to {topic}")


if __name__ == "__main__":
    main()
