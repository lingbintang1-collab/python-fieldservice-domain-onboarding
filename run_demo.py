import os

from src.fieldservice_service import InfraiClient, WorkOrder, onboard_and_follow_up


def main() -> None:
    recipient = os.environ.get("FIELD_SERVICE_EMAIL")
    domain = os.environ.get("FIELD_SERVICE_DOMAIN")
    if not recipient or not domain:
        raise SystemExit("Set FIELD_SERVICE_EMAIL and FIELD_SERVICE_DOMAIN")
    order = WorkOrder("WO-1042", "Mina Chen", ("photo-1.jpg", "photo-2.jpg"), "dispatched", recipient)
    print(onboard_and_follow_up(InfraiClient(), domain, order))


if __name__ == "__main__":
    main()
