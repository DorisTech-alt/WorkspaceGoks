# Online AI providers

Workbench supports local Ollama models and separately configured online providers. Online providers use the same main chat tool registry as local models. The server sends only the tools currently enabled in Workbench; connected MCP tools appear only when the connection is configured.

## Add a provider

Open **Skills, knowledge, settings → Connections → Online AI providers**. Pick a preset or choose Custom API, enter the API key, API base URL and one or more model IDs, select the provider's API protocol, save, and use **Test connection**. Then select the provider/model in the **Chat model** selector.

API keys are stored in the Workbench app-data file online_providers.json. Workbench does not return the key to the browser or commit it to the project repository. The local file is not encrypted by Workbench; protect the Windows account and device. Online calls are billed by the provider and require internet access.

## Presets

| Provider | Base URL | Protocol |
| --- | --- | --- |
| Google AI Studio Gemini | https://generativelanguage.googleapis.com/v1beta/openai/ | Chat Completions |
| Groq | https://api.groq.com/openai/v1 | Chat Completions |
| OpenRouter | https://openrouter.ai/api/v1 | Chat Completions |
| Cerebras | https://api.cerebras.ai/v1 | Chat Completions |
| NVIDIA NIM | https://integrate.api.nvidia.com/v1 | Chat Completions |
| SambaNova | https://api.sambanova.ai/v1 | Chat Completions |
| DeepSeek | https://api.deepseek.com | Chat Completions |
| Z.ai GLM | https://api.z.ai/api/paas/v4 | Chat Completions |
| Xingchi | https://api.xingchiapi.com/v1 | Responses |

The Xingchi model ID shown by the preset (gpt-6.1-sol) is an editable starting value, not a promise that every API key has access to that model. Use the model ID available to your account.

Xingchi is configured for the Responses API because recent upstream reports say its /chat/completions route has been disabled. It may also enforce a client allowlist. A valid key alone might therefore not permit a request from Workbench. Workbench surfaces the provider's client_not_allowed response and does not spoof another application's identity or bypass provider access restrictions.

For other gateways, choose the protocol they document. Custom providers can use either Chat Completions or Responses. Save a provider, then use **Fetch available models** to retrieve IDs from its OpenAI-compatible GET /models catalogue; providers that do not expose that endpoint require manual model IDs. The preset model value is only a starting suggestion.

Free access is provider/account/model dependent and quota limited. Google AI Studio, Groq and OpenRouter advertise free tiers; OpenRouter's :free model IDs have rate limits and the free catalogue changes. Cerebras and NVIDIA access may be trial/prototyping or account-tier limited; SambaNova availability and limits are account-specific. A provider preset does not guarantee free usage or function-calling support. Google evaluates free-tier eligibility per account/project, so some projects may be ineligible. Mistral's current Free mode includes no API inference usage, so it is not listed as a free API preset (a paid Mistral API key can still be added as a custom provider). Check each provider's current dashboard before relying on it.

## Online tool execution

Online models receive the current active Workbench tools, including file inspection/editing, project checks, web research, design tools, MCP connections, image generation when configured, and run_subagents. The exact set respects the user's enabled/disabled tool settings and available local integrations.

Online tool calls pass through the same server-side tool registry, action classification, permission checks, audit records, and approval prompts as local-model calls. File writes, shell commands, starting servers, image generation and connected-service mutations retain their existing safeguards. Do not approve an action unless you understand its scope.

The specialist sub-agent team can be invoked through run_subagents. Choose an installed local Ollama model or any saved online provider model for the specialist run. Each specialist can call the currently enabled read-only tools for web research, project inspection, file listing/reading and design-library inspection. The sandbox blocks file writes/deletes, shell commands, service start/stop, deployment, publishing and external mutations. The parent Workbench model reviews findings and performs approved changes through the normal approval and validation flow.

Some online providers or individual models do not support function calling. Workbench sends the enabled tools and reports provider errors rather than silently switching to a text-only mode. Provider function-calling support, model permissions, quota and client-access restrictions remain controlled by the provider.
