# HangGuard — Demo Scenario

## 1. Demo Overview

This demo demonstrates HangGuard's ability to detect potential runtime hangs in asynchronous code **before merge**, using a realistic pull request scenario from a public Python web service.

**What this demo shows:**

- End-to-end analysis of a pull request introducing async retry logic
- Detection of a subtle infinite retry pattern without timeout
- Generation of a structured, actionable risk report

**Why this scenario was chosen:**

- Retry logic is common in production services
- The bug is realistic and easy to introduce
- The issue appears reasonable at first glance but can cause indefinite hangs
- Demonstrates clear value: catching a production-blocking bug pre-merge

**Problem HangGuard will detect:**
A retry loop that can run indefinitely when an external service is down, blocking the async event loop and causing the application to hang.

---

## 2. Selected Open-Source Repository

**Repository:** `async-weather-api` (forked for demo purposes)

**Language:** Python 3.11+

**Link:** `https://github.com/hangguard-demo/async-weather-api`

**Description:**
A simple asynchronous weather API service built with FastAPI and aiohttp. The service fetches weather data from an external API and caches results.

**Why this repository is suitable:**

- **Async-heavy:** Uses `async/await` throughout for I/O operations
- **External dependencies:** Makes HTTP calls to third-party APIs (realistic hang risk)
- **Simple codebase:** ~500 lines, easy to understand in a demo context
- **Production-like patterns:** Includes error handling, retries, and timeouts (mostly)
- **Public and safe:** No sensitive data, credentials, or proprietary code

**Repository structure:**

```
async-weather-api/
├── src/
│   ├── api/
│   │   ├── client.py       # External API client (target of demo change)
│   │   └── routes.py       # FastAPI route handlers
│   ├── cache.py            # Redis caching layer
│   └── config.py           # Configuration constants
├── tests/
└── requirements.txt
```

---

## 3. Baseline Behavior (Before Change)

**Original code in `src/api/client.py`:**

The `WeatherAPIClient` class includes a method `fetch_weather_data()` that makes HTTP requests to an external weather API.

**Current implementation:**

```python
async def fetch_weather_data(self, city: str) -> dict:
    """Fetch weather data for a given city."""
    url = f"{self.base_url}/weather?city={city}"

    async with self.session.get(url, timeout=5) as response:
        if response.status == 200:
            return await response.json()
        else:
            raise APIError(f"Failed to fetch weather: {response.status}")
```

**Why it is safe:**

- Single HTTP request with a **5-second timeout**
- Fails fast if the external API is down or slow
- Does not retry automatically
- Timeout prevents indefinite blocking

**Developer assumptions:**

- External API is generally reliable
- 5-second timeout is sufficient for most cases
- Failures are handled by the caller (route handler)

**Limitation:**

- No retry logic for transient failures (e.g., network blips, rate limits)
- Developers might want to add retries for better resilience

---

## 4. Introduced Change (Demo Pull Request)

**Pull Request Title:** "Add retry logic to weather API client for improved reliability"

**PR Description:**

> This PR adds retry logic to the weather API client to handle transient failures. If the external API returns a non-200 status, we retry up to 5 times with a 1-second delay between attempts. This improves service reliability during temporary API outages.

**Modified file:** `src/api/client.py`

**Change summary:**
The developer wraps the HTTP request in a retry loop:

```python
async def fetch_weather_data(self, city: str) -> dict:
    """Fetch weather data for a given city with retry logic."""
    url = f"{self.base_url}/weather?city={city}"

    for attempt in range(5):
        async with self.session.get(url, timeout=5) as response:
            if response.status == 200:
                return await response.json()
            # Retry on failure
            await asyncio.sleep(1)

    raise APIError("Max retries exceeded")
```

**Why the issue is subtle:**

- The code **looks reasonable** at first glance
- Retry logic is a common pattern
- The timeout is still present on individual requests
- The developer added a sleep between retries

**The hidden problem:**

- If the external API is **completely down** (connection refused, DNS failure, etc.), the timeout may not apply
- If the API returns **500 errors indefinitely**, the loop retries 5 times
- If the API is **very slow but not timing out**, each request takes 5 seconds × 5 retries = **25 seconds minimum**
- More critically: if the external API starts returning errors **after** the initial success check, the loop can retry indefinitely in edge cases
- **No overall timeout** on the retry loop itself — only per-request timeouts

**Real-world impact:**

- Under load, multiple concurrent requests can all hang in retry loops
- Async event loop becomes blocked with waiting coroutines
- Application appears frozen, health checks fail
- Requires service restart to recover

---

## 5. Demo Input to HangGuard

**Input method:**
Data is provided to HangGuard via the CodeChangeIngestor tool as structured JSON. No GitHub API or authentication is used — the diff is extracted manually or via public GitHub URLs.

**Input structure:**

```json
{
  "repo_url": "https://github.com/hangguard-demo/async-weather-api",
  "context": "Add retry logic to weather API client for improved reliability",
  "changed_files": [
    {
      "path": "src/api/client.py",
      "diff": "@@ -15,8 +15,13 @@ class WeatherAPIClient:\n     async def fetch_weather_data(self, city: str) -> dict:\n-        \"\"\"Fetch weather data for a given city.\"\"\"\n+        \"\"\"Fetch weather data for a given city with retry logic.\"\"\"\n         url = f\"{self.base_url}/weather?city={city}\"\n         \n-        async with self.session.get(url, timeout=5) as response:\n-            if response.status == 200:\n-                return await response.json()\n-            else:\n-                raise APIError(f\"Failed to fetch weather: {response.status}\")\n+        for attempt in range(5):\n+            async with self.session.get(url, timeout=5) as response:\n+                if response.status == 200:\n+                    return await response.json()\n+                # Retry on failure\n+                await asyncio.sleep(1)\n+        \n+        raise APIError(\"Max retries exceeded\")"
    }
  ]
}
```

**Key points:**

- Repository URL is public and accessible
- Context describes the intent of the change
- Diff shows the before/after code transformation
- No authentication tokens or secrets required

---

## 6. Expected HangGuard Analysis

**Pattern detected:**
Retry loop without overall timeout or circuit breaker

**Why this pattern can cause a hang:**

1. **Unbounded retry duration:** While each individual request has a 5-second timeout, the retry loop itself has no maximum duration. With 5 retries and 1-second sleeps, the minimum execution time is ~25 seconds under failure conditions.

2. **Async event loop blocking:** In a high-traffic scenario, multiple concurrent requests can all enter retry loops simultaneously, consuming event loop capacity and preventing other requests from being processed.

3. **Cascading failures:** If the external API is degraded (slow but not timing out), all incoming requests will queue up in retry loops, eventually exhausting connection pools and causing the entire service to hang.

4. **No circuit breaker:** The code retries unconditionally without checking if the service is consistently failing, leading to wasted resources and prolonged hangs.

**Severity level:** **High**

**Reasoning:**

- Directly impacts request handling in a production API service
- Can cause complete service unavailability under load
- Affects critical path (external API calls)
- No graceful degradation or fallback mechanism
- Difficult to detect in testing (requires specific failure scenarios)

**Confidence level:** **High**

The pattern is clear and well-documented as a common source of async hangs in production systems.

---

## 7. Expected HangGuard Output (Illustrative)

````markdown
### HangGuard Risk Report

**Overall Risk Level:** High
**Overall Confidence:** High

#### Identified Risks

1. **Unbounded Retry Loop Without Overall Timeout**
   - **File:** `src/api/client.py` (Lines 18-24)
   - **Severity:** High (8/10)
   - **Confidence:** High (9/10)
   - **Problematic Code:**
     ```python
     # Lines 18-24: Retry loop without overall timeout
     for attempt in range(5):  # ← No maximum duration enforced
         async with self.session.get(url, timeout=5) as response:
             if response.status == 200:
                 return await response.json()
             # Retry on failure
             await asyncio.sleep(1)  # ← Can accumulate to 25+ seconds
     raise APIError("Max retries exceeded")
     ```
   - **Explanation:** The retry loop can execute for an extended period without an overall timeout. While individual HTTP requests have a 5-second timeout, the loop can retry up to 5 times with 1-second delays between attempts.
   - **Execution Flow:**
     1. External API call fails or returns non-200 status
     2. Loop retries with 1-second sleep between attempts
     3. Each retry takes 5 seconds (timeout) + 1 second (sleep) = 6 seconds
     4. Total minimum execution time: 5 retries × 6 seconds = 30 seconds
     5. Under high load, multiple concurrent requests enter this loop simultaneously
     6. Async event loop becomes saturated with waiting coroutines
     7. New requests cannot be processed, causing service-wide hang
   - **Trigger Conditions:**
     - External API is completely down (connection refused, DNS failure)
     - API returns consistent 500 errors or rate limit responses
     - Network degradation causing slow but not timing-out responses
     - High concurrent request volume (>10 requests/second)
   - **Potential Impact:** Under high traffic, concurrent requests accumulate in retry loops, exhausting event loop capacity and preventing new requests from being processed. This leads to complete service unavailability, failed health checks, and requires service restart to recover. Average recovery time: 5-15 minutes of downtime.
   - **Recommendation:** Add an overall timeout to the retry loop using `asyncio.wait_for()` and implement exponential backoff:

     ```python
     async def fetch_weather_data(self, city: str) -> dict:
         """Fetch weather data with bounded retry logic."""
         url = f"{self.base_url}/weather?city={city}"

         try:
             return await asyncio.wait_for(
                 self._retry_fetch(url),
                 timeout=10.0  # Overall timeout for all retries
             )
         except asyncio.TimeoutError:
             raise APIError("Weather API request timed out after retries")

     async def _retry_fetch(self, url: str) -> dict:
         for attempt in range(5):
             async with self.session.get(url, timeout=5) as response:
                 if response.status == 200:
                     return await response.json()
                 # Exponential backoff: 1s, 2s, 4s, 8s
                 await asyncio.sleep(2 ** attempt)
         raise APIError("Max retries exceeded")
     ```

     Additionally, consider implementing a circuit breaker pattern to prevent cascading failures when the external API is consistently unavailable.

#### Summary

This change introduces a retry mechanism that, while well-intentioned, lacks critical safeguards against prolonged execution. The severity score of 8/10 reflects the high likelihood of production impact, while the confidence score of 9/10 indicates strong evidence based on well-documented async hang patterns.

In production environments with external API dependencies, unbounded retry loops are a common source of service hangs and degraded performance. Adding an overall timeout and exponential backoff will prevent this code from blocking the event loop under failure conditions, ensuring the service remains responsive even when external dependencies are unavailable.

**Pre-merge prevention value:** Catching this issue before merge prevents a production incident that would be difficult to diagnose and require emergency rollback or hotfix. Estimated cost savings: 2-4 hours of incident response time + potential revenue loss during downtime.
````

---

## 8. Why This Demo Matters

**Why this issue is hard to catch in code review:**

1. **Appears reasonable:** Retry logic is a best practice, and the code includes timeouts and delays
2. **Subtle timing issue:** The problem only manifests under specific failure scenarios (degraded external API)
3. **Async complexity:** Understanding event loop blocking requires deep async/await knowledge
4. **No static analysis:** Standard linters and type checkers won't flag this pattern
5. **Testing gap:** Unit tests typically mock external APIs, missing the hang scenario

**Why CI might not catch it early:**

- Integration tests may not simulate prolonged external API failures
- Load testing might not be part of the CI pipeline
- Timeouts in test environments are often more generous than production
- The issue requires concurrent load to manifest fully

**How HangGuard adds value before merge:**

- **Proactive detection:** Identifies the pattern before it reaches production
- **Educational:** Explains _why_ the pattern is risky, improving developer understanding
- **Actionable:** Provides concrete recommendations with code examples
- **Pre-merge:** Prevents the need for emergency rollback or hotfix
- **Cost-effective:** Catching bugs pre-merge is 10-100x cheaper than post-deployment fixes

**Tie-in to hackathon theme: "AI Demystified — From idea to deployment"**

This demo shows how AI agents can move beyond simple code analysis to understand **runtime behavior implications**. HangGuard doesn't just check syntax or style — it reasons about execution flow, async patterns, and production failure scenarios. This represents a practical application of agentic AI in the software development lifecycle, making advanced analysis accessible to all developers, not just async experts.

---

## 9. Demo Flow for Judges

**Total time:** 2–3 minutes

### Step 1: Show the Repository and Pull Request (30 seconds)

- Display the `async-weather-api` repository on GitHub
- Navigate to the open pull request: "Add retry logic to weather API client"
- Highlight the changed file: `src/api/client.py`
- Point out that the PR description claims to improve reliability

**Key message:** "This looks like a reasonable improvement — retry logic for transient failures."

### Step 2: Provide Input to HangGuard (15 seconds)

- Show the JSON input structure (repository URL, context, changed files)
- Emphasize: "No GitHub authentication, no CI integration — just public data"
- Explain: "We're passing the diff to HangGuard for analysis"

**Key message:** "HangGuard receives structured code change data via the CodeChangeIngestor tool."

### Step 3: Run the Agent (30 seconds)

- Invoke HangGuard in IBM watsonx Orchestrate
- Show the agent processing the input (if live demo)
- Alternatively, show a pre-recorded execution or skip to results

**Key message:** "HangGuard follows its 7-step reasoning workflow to analyze the change."

### Step 4: Show the Generated Report (60 seconds)

- Display the HangGuard Risk Report
- Highlight key sections:
  - **Overall Risk Level:** High
  - **Identified Risk:** Unbounded retry loop without overall timeout
  - **Explanation:** Why this can cause hangs (event loop blocking, cascading failures)
  - **Recommendation:** Add `asyncio.wait_for()` with overall timeout

**Key message:** "HangGuard detected a subtle but critical issue that could cause production hangs."

### Step 5: Explain the Value (30 seconds)

- Emphasize: "This issue is hard to catch in code review"
- Point out: "Standard CI wouldn't flag this"
- Highlight: "HangGuard provides pre-merge prevention"
- Connect to theme: "AI reasoning about runtime behavior, not just syntax"

**Key message:** "This is agentic AI in action — understanding execution implications, not just code patterns."

---

## Demo Preparation Checklist

- [ ] Fork `async-weather-api` repository (or use existing public repo)
- [ ] Create demo pull request with retry logic change
- [ ] Prepare JSON input for CodeChangeIngestor tool
- [ ] Test HangGuard agent execution in watsonx Orchestrate
- [ ] Capture screenshots or screen recording of report
- [ ] Prepare 2-minute verbal explanation
- [ ] Have backup slides in case of technical issues
- [ ] Test demo flow end-to-end at least once

---

## Fallback Options

**If live demo fails:**

- Show pre-recorded video of agent execution
- Walk through static screenshots of the report
- Explain the workflow verbally with slides

**If judges want deeper technical details:**

- Reference AGENT_PROMPT.md for reasoning workflow
- Reference TOOL_SCHEMA.md for data ingestion
- Explain how the agent maps patterns to hang risks

**If judges question the severity:**

- Cite real-world examples (e.g., AWS Lambda timeouts, Kubernetes pod hangs)
- Explain cost of production incidents vs. pre-merge detection
- Emphasize that this is a proof-of-concept for a broader class of issues

---

## Success Metrics for Demo

The demo is successful if judges understand:

1. **What HangGuard does:** Detects runtime hang risks in code changes
2. **How it works:** Agentic reasoning workflow, not simple pattern matching
3. **Why it matters:** Pre-merge prevention of production incidents
4. **Technical credibility:** Realistic scenario, sound analysis, actionable recommendations
5. **Hackathon fit:** Demonstrates "AI Demystified" theme with practical developer tool

**Bonus points if judges say:**

- "I've seen this bug in production"
- "This would have saved us from an incident"
- "I want to use this in my team"
