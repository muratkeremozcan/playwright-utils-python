# Migration from Java or TypeScript

The Python library follows the Java port's API testing scope. Install the pytest
extra to compose fixture dependencies and use the plain functions and classes
from any Python code.

| TypeScript | Java | Python |
| --- | --- | --- |
| `api-request` | `ApiRequest`, `ApiOperation` | `playwright_utils.api` fluent builders and typed operation descriptors |
| `api-request/schema-validation` | `SchemaValidator` | `playwright_utils.schema`, JSON Schema and OpenAPI |
| `auth-session` | `AuthSession` | `playwright_utils.auth` and pytest token fixtures |
| `recurse` | `Recurse` | `recurse`, `recurse_until_asserted` |
| `log` | `Log`, `LogExtension` | `log` and pytest node-scoped files |
| `webhook` | `WebhookRegistry` | `WebhookRegistry` and the `webhooks` fixture |
| `file-utils` | CSV, XLSX, PDF, ZIP readers | `playwright_utils.files`; API bytes replace page download helpers |
| `burn-in` | Gradle class dependency analyzer | `playwright-utils-burn-in` with Python import and pytest collection analysis |
| `intercept-network-call`, `network-recorder`, `network-error-monitor` | Browser-only utilities outside the Java scope | Use Playwright's page APIs |

Python uses seconds for request, polling and webhook timeouts. A typed reply can
use a dataclass, Pydantic model, or parameterized type. Replace JUnit extension
annotations with named pytest fixtures and markers. Activate only the extras
your consumer needs.
