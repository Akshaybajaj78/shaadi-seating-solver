# V3 hosting considerations

This release is a runnable local Python/SQLite application. Server-side layout persistence supports multiple sessions against one server, not a provisioned cloud or real-time collaboration service.

For a hosted proof of concept, use a single persistent server instance with Python 3.10+, a persistent volume for `SHAADI_DB`, an HTTPS reverse proxy, `SHAADI_SECURE_COOKIES=1`, and an appropriate bind host/port. The original static Amplify + Lambda infrastructure is not compatible with the new V3 local API. Do not deploy it expecting these APIs to work.

Before public production deployment, replace the development HTTP server with a production web framework/server; implement robust rate limits, email verification/reset, stronger operational monitoring and automated backups, and review privacy and data retention. Configure HTTPS and pass the original Host header for same-origin checks. Use a managed database for multi-instance operation rather than sharing a SQLite file across servers. Keep Groq credentials server-side. No cloud resources have been created or tested.
