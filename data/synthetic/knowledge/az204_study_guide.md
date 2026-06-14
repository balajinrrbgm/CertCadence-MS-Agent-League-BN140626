# AZ-204 Study Guide — Developing Solutions for Microsoft Azure (SYNTHETIC)

> Synthetic study material for demonstration. Source ID: DOC-AZ204.

## Skill Areas & Weightings
1. **Develop Azure compute solutions** (~25%) — Azure Functions, container apps,
   App Service web apps.
2. **Develop for Azure storage** (~15%) — Blob storage, Cosmos DB data access.
3. **Implement Azure security** (~20%) — authentication, authorization, Key Vault,
   managed identities.
4. **Monitor, troubleshoot, and optimize** (~15%) — Application Insights,
   caching, CDN.
5. **Connect to and consume Azure services & third-party services** (~25%) — API
   Management, event-based and message-based solutions.

## Key Concepts
- **Azure Functions** support triggers (HTTP, timer, queue) and bindings that
  remove boilerplate connection code.
- **Durable Functions** enable stateful orchestration patterns: function
  chaining, fan-out/fan-in, and human interaction.
- **Blob storage** access tiers (hot, cool, cold, archive) trade cost for
  retrieval latency.
- **Managed identities** let code authenticate to Azure services without storing
  secrets.

## Common Pitfalls
- Confusing **authentication** (who you are) with **authorization** (what you can do).
- Forgetting that **archive tier** blobs must be rehydrated before reading.
