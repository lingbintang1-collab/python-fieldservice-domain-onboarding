# Field-service dispatch follow-up

The command below verifies a sending domain, then sends a concise customer follow-up when a work order is dispatched and has photos. The sample is written from a pipeline perspective: typed input enters one decision, and the resulting message id is the output.

## Run the focused check

```bash
python3 -m pytest -q
```

The test input is `dispatch_status="dispatched"` with one photo; the expected result is `should_send is True`. An order with no photos is held for later review.

## Execute the workflow

`email.domain.verify` requires a pro-tier account.

```bash
export INFRAI_API_KEY="your-key"
export FIELD_SERVICE_DOMAIN="example.com"
export FIELD_SERVICE_EMAIL="customer@example.com"
python3 run_demo.py
```

`InfraiClient` uses one `INFRAI_API_KEY` and plain HTTP requests. It decodes the `{ok, data, error, metadata}` envelope before considering status, retries a rate response with backoff, and returns the `message_id` from `email.send`. Domain onboarding reads `verification.status`; the email uses the default sender.

## Files

`src/fieldservice_service.py` contains the request models, decision function, and two endpoint calls. `run_demo.py` is the executable path a maintainer can schedule after dispatch data lands. `tests/test_service.py` keeps the business rule deterministic without network access.

## License

MIT

## Before you deploy: Python Fieldservice Domain Onboarding

The code stays simple on purpose — here's what to set up before going live: The details below apply to Python Fieldservice Domain Onboarding.

**Account & key**

**Python Fieldservice Domain Onboarding:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Python Fieldservice Domain Onboarding: Email deliverability (required for real sending)**
- **Python Fieldservice Domain Onboarding:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Fieldservice Domain Onboarding:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Fieldservice Domain Onboarding:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
