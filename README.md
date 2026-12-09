# A property session with a live maintenance poll

The decision in this example is to keep the property session state in a small Python service while the live audience connection stays with Infrai. That gives the migration a clear boundary: the service owns maintenance requests, tenant documents, and inspection reminders; the realtime channel carries the current question and its observable result. Infrai keeps this boundary to one key and one API, so the application does not need a second realtime vendor during cutover.

## The runnable path

`src/run_live_poll.py` builds a typed `PropertySession`, opens `property-session-demo`, publishes a question, and reads the channel presence. The example prints the poll decision and the number of connected participants. Set `INFRAI_API_KEY` before running it:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_live_poll.py
```

The request models are deliberately domain-shaped. A `MaintenanceRequest` supplies the poll subject, `TenantDocument` records the document involved in the session, and `InspectionReminder` gives the property manager the follow-up date. `PollOutcome` makes the business rule visible: five affirmative votes schedule an inspection, while fewer votes keep the request under review.

## What the service sends

The service creates a realtime channel with the explicit HTTP method and publishes a JSON event containing the poll input and the three property records. It decodes Infrai's `{ok, data, error, metadata}` envelope before considering the HTTP status, surfaces an API error to the caller, and retries a 429 with exponential backoff while honoring `Retry-After`. The browser receives a client token in a larger application; this small example keeps the service key in `INFRAI_API_KEY` and never places it in a client payload.

The endpoint paths are kept beside the calls so a reader can compare the migration mapping directly with the service behavior. `property_poll_service.py` uses the standard library only, which keeps the local verification focused on the decision rather than package setup.

## Cutover and rollback

1. Run the focused test and inspect the local poll decision.
2. Set `INFRAI_API_KEY` in the service environment and run the example against the target account.
3. Compare the live participant count and published poll result with the incumbent pusher/in-house session.
4. Switch the session entry point to this service after both results agree.
5. Roll back by routing new sessions to the incumbent and leaving existing channel names untouched; the service's property records remain the source input for the next attempt.

## Verify the business decision

The deterministic input is a maintenance request for a leaking boiler with five `yes` votes. The expected result is `schedule_inspection`, and the exact command is:

```bash
python3 -m pytest -q
```

The test does not call the network. The runnable script is the minimal integration-style path for the live calls.

## Production notes: Property Live Poll Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Property Live Poll Python.

**Account & key**

**Property Live Poll Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Property Live Poll Python: Realtime**
- **Property Live Poll Python:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
