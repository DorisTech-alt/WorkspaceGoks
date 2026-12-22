# Online AI providers

Workbench supports local Ollama models and separately configured online providers. Online providers use the same main chat tool registry as local models. The server sends only the tools currently enabled in Workbench; connected MCP tools appear only when the connection is configured.

## Add a provider

Open **Skills, knowledge, settings → Connections → Online AI providers**. Pick a preset or choose Custom API, enter the API key, API base URL and one or more model IDs, select the provider's API protocol, save, and use **Test connection**. Then select the provider/model in the **Chat model** selector.

API keys are stored in the Workbench app-data file online_providers.json. Workbench does not return the key to the browser or commit it to the project repository. The local file is not encrypted by Workbench; protect the Windows account and device. Online calls are billed by the provider and require internet access.

## Presets

| Provider | Base URL | Protocol |
| --- | --- | --- |
| DeepSeek | https://api.deepseek.com | Chat Completions |
| Z.ai GLM | https://api.z.ai/api/paas/v4 | Chat Completions |
| OpenRouter | https://openrouter.ai/api/v1 | Chat Completions |
| Xingchi | https://api.xingchiapi.com/v1 | Responses |

The Xingchi model ID shown by the preset (gpt-6.1-sol) is an editable starting value, not a promise that every API key has access to that model. Use the model ID available to your account.

Xingchi is configured for the Responses API because recent upstream reports say its /chat/completions route has been disabled. It may also enforce a client allowlist. A valid key alone might therefore not permit a request from Workbench. Workbench surfaces the provider's client_not_allowed response and does not spoof another application's identity or bypass provider access restrictions.

For other gateways, choose the protocol they document. Custom providers can use either Chat Completions or Responses.

## Online tool execution

Online models receive the current active Workbench tools, including file inspection/editing, project checks, web research, design tools, MCP connections, image generation when configured, and run_subagents. The exact set respects the user's enabled/disabled tool settings and available local integrations.

Online tool calls pass through the same server-side tool registry, action classification, permission checks, audit records, and approval prompts as local-model calls. File writes, shell commands, starting servers, image generation and connected-service mutations retain their existing safeguards. Do not approve an action unless you understand its scope.

The specialist sub-agent team can be invoked through run_subagents. It returns reviewable recommendations. Sub-agents do not independently read or write project files, run commands, or deploy services; the parent Workbench model must review their recommendations and perform any approved work through the normal tool and approval flow.

Some online providers or individual models do not support function calling. Workbench sends the enabled tools and reports provider errors rather than silently switching to a text-only mode. Provider function-calling support, model permissions, quota and client-access restrictions remain controlled by the provider.
