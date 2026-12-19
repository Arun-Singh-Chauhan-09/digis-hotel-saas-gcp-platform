"""Publishes accepted PMS events to Pub/Sub (the emulator on kind, the real service on GCP)."""

from typing import Protocol


class Publisher(Protocol):
    def publish(self, data: bytes, **attributes: str) -> None: ...


class MemoryPublisher:
    def __init__(self) -> None:
        self.published: list[tuple[bytes, dict[str, str]]] = []
        self.fail = False

    def publish(self, data: bytes, **attributes: str) -> None:
        if self.fail:
            raise RuntimeError("publish failed")
        self.published.append((data, attributes))


class PubSubPublisher:
    def __init__(self, project: str, topic: str) -> None:
        from google.cloud import pubsub_v1

        self._client = pubsub_v1.PublisherClient()
        self._topic = self._client.topic_path(project, topic)

    def publish(self, data: bytes, **attributes: str) -> None:
        # Block until Pub/Sub confirms, so we only answer 202 once the event is durable.
        self._client.publish(self._topic, data, **attributes).result(timeout=10)
