from property_poll_service import InfraiRealtime, example_session


def main() -> None:
    channel = "property-session-demo"
    session, outcome = example_session()
    realtime = InfraiRealtime()
    realtime.create_channel(channel)
    realtime.publish_poll(channel, "property-management-demo", session, outcome)
    presence = realtime.presence(channel)
    print({"property_id": session.property_id, "decision": outcome.decision, "participants": presence.get("data", {}).get("count", 0)})


if __name__ == "__main__":
    main()
