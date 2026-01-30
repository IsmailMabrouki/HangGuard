# HangGuard — GitHubDiffFetcher Tool Schema

## 1. Tool Name

**GitHubDiffFetcher**

---

## 2. Tool Purpose

The GitHubDiffFetcher tool serves as the frictionless data retrieval mechanism for the HangGuard agent, enabling it to fetch unified diffs from public GitHub pull requests without authentication or API complexity.

**What it does:**

- Fetches raw unified diff content from public GitHub pull requests
- Uses GitHub's public `.diff` endpoint (no authentication required)
- Parses the diff to extract changed file paths and their modifications
- Structures the data for seamless handoff to CodeChangeIngestor
- Provides deterministic, reproducible data retrieval

**Why it exists:**

- Eliminates manual copy-paste of pull request diffs
- Avoids GitHub API authentication, rate limits, and token management
- Enables one-step ingestion from a simple PR URL
- Maintains hackathon proof-of-concept simplicity
- Provides a clean separation between data retrieval and data normalization

**Design philosophy:**

- Zero authentication or credentials required
- Public data only (no private repository access)
- Read-only operations (never modifies repositories)
- Transparent and deterministic behavior
- Optimized for demo simplicity and judge comprehension
- No analysis or reasoning (pure data retrieval)

---

## 3. Design Principles

- **Frictionless Access** — No GitHub tokens, API keys, or OAuth flows required
- **Public Data Only** — Operates exclusively on publicly accessible pull requests
- **Read-Only Operations** — Never writes to repositories or creates comments
- **Deterministic Retrieval** — Same PR URL always produces same diff output
- **Hackathon-Proof-of-Concept Scope** — Optimized for demo clarity, not production scale
- **Zero External Dependencies** — No GitHub API client libraries or authentication layers
- **Transparent Data Flow** — Clear input-to-output transformation with no hidden logic
- **Single Responsibility** — Retrieves data only; does not normalize, analyze, or reason

---

## 4. Input Schema (STRICT)

The tool accepts a JSON object with the following structure:

```json
{
  "pr_url": "string (required)"
}
```

### Field Definitions

**`pr_url`** (required)

- Type: `string`
- Description: Public GitHub pull request URL
- Format: `https://github.com/{owner}/{repo}/pull/{number}`
- Example: `"https://github.com/example/async-service/pull/42"`
- Constraints:
  - Must be a valid GitHub pull request URL
  - Must be publicly accessible (no private repositories)
  - Must follow the standard GitHub PR URL format
  - Pull request must exist and be open or merged (not deleted)

### Validation Rules

- URL must match the pattern: `https://github.com/{owner}/{repo}/pull/{number}`
- Owner, repository name, and PR number must be non-empty
- PR number must be a positive integer
- Repository must be publicly accessible
- No authentication tokens or credentials accepted

### Supported URL Formats

**Valid:**

- `https://github.com/owner/repo/pull/123`
- `https://github.com/owner/repo/pull/123/`
- `https://github.com/owner/repo/pull/123#issuecomment-456`

**Invalid:**

- `https://github.com/owner/repo/pulls` (not a specific PR)
- `https://github.com/owner/repo/issues/123` (issue, not PR)
- `https://github.com/owner/repo/commit/abc123` (commit, not PR)
- Private repository URLs (will fail to fetch)

---

## 5. Output Schema (STRICT)

The tool returns a JSON object structured for direct input to CodeChangeIngestor:

```json
{
  "repo_url": "string",
  "context": "string",
  "changed_files": [
    {
      "path": "string",
      "diff": "string"
    }
  ],
  "metadata": {
    "pr_number": "number",
    "pr_url": "string",
    "fetch_timestamp": "string (ISO 8601)",
    "total_files": "number"
  }
}
```

### Field Definitions

**`repo_url`** (required)

- Type: `string`
- Description: Repository URL extracted from the PR URL
- Format: `https://github.com/{owner}/{repo}`
- Example: `"https://github.com/example/async-service"`

**`context`** (required)

- Type: `string`
- Description: Pull request context for analysis
- Format: `"PR #{number}: {title}"` or `"PR #{number}"` if title unavailable
- Example: `"PR #42: Add retry logic to API client"`
- Fallback: If PR title cannot be extracted, uses `"PR #{number}"`

**`changed_files`** (required)

- Type: `array`
- Description: List of files modified in the pull request
- Min items: 1 (PRs with no file changes are invalid)
- Max items: 100 (hackathon scope limit)

**`changed_files[].path`** (required)

- Type: `string`
- Description: Relative file path from repository root
- Format: Unix-style path separators
- Example: `"src/api/client.py"`
- Extracted from diff headers: `diff --git a/path b/path`

**`changed_files[].diff`** (required)

- Type: `string`
- Description: Unified diff content for this file
- Format: Standard git unified diff format
- Includes:
  - Diff header (`diff --git a/path b/path`)
  - File mode changes (if any)
  - Hunk headers (`@@ -start,count +start,count @@`)
  - Context lines (unchanged)
  - Removed lines (prefixed with `-`)
  - Added lines (prefixed with `+`)
- Preserves original formatting and whitespace

**`metadata`** (required)

- Type: `object`
- Description: Additional information about the fetch operation

**`metadata.pr_number`** (required)

- Type: `number`
- Description: Pull request number extracted from URL
- Example: `42`

**`metadata.pr_url`** (required)

- Type: `string`
- Description: Original pull request URL provided as input
- Example: `"https://github.com/example/async-service/pull/42"`

**`metadata.fetch_timestamp`** (required)

- Type: `string`
- Description: ISO 8601 timestamp of when the diff was fetched
- Example: `"2026-01-30T20:15:00.000Z"`

**`metadata.total_files`** (required)

- Type: `number`
- Description: Count of files in the changed_files array
- Example: `3`

### Output Guarantees

- No analysis, risk assessment, or reasoning included
- Deterministic output for identical PR state
- All file paths normalized to Unix-style format
- Diff content preserved exactly as returned by GitHub
- Empty diffs (no changes) result in error, not empty array
- Metadata is informational only, not used for analysis

---

## 6. Agent Interaction Flow

The GitHubDiffFetcher tool integrates with the HangGuard agent workflow as the first step in the analysis pipeline:

### Step-by-Step Flow

**1. Agent Receives Task**

- User provides a GitHub pull request URL for analysis
- Agent determines that diff data needs to be fetched
- Agent constructs a tool invocation with the PR URL

**2. GitHubDiffFetcher Execution**

- Tool validates the PR URL format
- Tool constructs the `.diff` endpoint URL: `{pr_url}.diff`
- Tool fetches the raw unified diff from GitHub's public endpoint
- Tool parses the diff to extract file paths and per-file diffs
- Tool extracts PR number and attempts to extract PR title (if available)
- Tool structures the data for CodeChangeIngestor compatibility

**3. GitHubDiffFetcher Response**

- Tool returns structured JSON with repo_url, context, and changed_files
- Output is ready for direct input to CodeChangeIngestor
- No analysis or risk assessment is performed

**4. CodeChangeIngestor Execution**

- Agent passes GitHubDiffFetcher output to CodeChangeIngestor
- CodeChangeIngestor normalizes the data (language detection, line counts, etc.)
- CodeChangeIngestor returns analysis-ready structured data

**5. HangGuard Agent Analysis**

- Agent receives normalized data from CodeChangeIngestor
- Agent follows the 7-step reasoning workflow (AGENT_PROMPT.md)
- Agent produces final HangGuard Risk Report

### Data Flow Diagram

```
User Input (PR URL)
    ↓
GitHubDiffFetcher Tool
    ↓
Structured Diff Data
    ↓
CodeChangeIngestor Tool
    ↓
Normalized Analysis Data
    ↓
HangGuard Agent (7-Step Workflow)
    ↓
Risk Report
```

### Key Integration Points

- GitHubDiffFetcher output `repo_url` becomes CodeChangeIngestor input `repo_url`
- GitHubDiffFetcher output `context` becomes CodeChangeIngestor input `context`
- GitHubDiffFetcher output `changed_files` becomes CodeChangeIngestor input `changed_files`
- No data transformation required between tools (direct compatibility)
- Agent orchestrates the two-tool pipeline automatically

### Separation of Concerns

**GitHubDiffFetcher responsibilities:**

- Fetch raw diff from GitHub
- Parse diff into file-level chunks
- Extract PR metadata (number, title)
- Structure data for CodeChangeIngestor

**CodeChangeIngestor responsibilities:**

- Normalize file paths
- Detect programming languages
- Extract line-level changes
- Compute change statistics
- Prepare data for pattern detection

**HangGuard Agent responsibilities:**

- Orchestrate tool invocations
- Analyze patterns for hang risks
- Classify severity and confidence
- Generate risk report with recommendations

---

## 7. Constraints & Non-Goals

### What the Tool Does NOT Do

- **No Code Analysis:** Tool does not detect patterns, risks, or issues
- **No Risk Classification:** Tool does not assess severity or confidence
- **No Reasoning:** Tool does not explain or interpret code changes
- **No Authentication:** Tool does not use GitHub tokens, API keys, or OAuth
- **No GitHub API Usage:** Tool does not call REST or GraphQL endpoints
- **No Private Repository Access:** Tool only works with public repositories
- **No Code Execution:** Tool never runs, compiles, or interprets code
- **No Repository Modification:** Tool is strictly read-only
- **No Comment Generation:** Tool does not post comments to pull requests
- **No Persistent Storage:** Tool does not cache or store diff data
- **No PR Title Fetching (Optional):** If PR title is unavailable from diff metadata, tool uses PR number only

### Intentionally Avoided Problems

- **GitHub API Rate Limits:** By using the public `.diff` endpoint, tool avoids authentication and rate limiting
- **Token Management:** No secrets, credentials, or OAuth flows to manage
- **API Complexity:** No need to understand GitHub's REST or GraphQL API structure
- **Webhook Infrastructure:** No server setup or event handling required
- **Scalability Challenges:** Designed for demo scope, not production traffic
- **Multi-Repository Orchestration:** Single PR per invocation keeps it simple

### Scope Boundaries

- **Hackathon-Appropriate:** Optimized for demo clarity and judge comprehension
- **Proof-of-Concept:** Not intended for production deployment without significant hardening
- **Public Data Only:** Assumes all analyzed PRs are publicly accessible
- **Manual Invocation:** Expects human-triggered analysis, not automated CI triggers
- **Single PR Focus:** Does not support batch processing or multi-PR analysis

### Known Limitations

- Cannot fetch diffs from private repositories
- Cannot access PR metadata beyond what's in the diff (e.g., comments, reviews)
- Cannot handle PRs with more than 100 changed files (hackathon limit)
- Cannot fetch diffs from deleted or force-pushed PRs
- No retry logic for transient network failures (fails fast)
- No caching of previously fetched diffs

---

## 8. Example Usage (Illustrative)

### Example Input

```json
{
  "pr_url": "https://github.com/example/async-service/pull/42"
}
```

### Example GitHub Diff Endpoint

The tool internally constructs and fetches from:

```
https://github.com/example/async-service/pull/42.diff
```

### Example Raw Diff (from GitHub)

```diff
diff --git a/src/api/client.py b/src/api/client.py
index 1234567..abcdefg 100644
--- a/src/api/client.py
+++ b/src/api/client.py
@@ -15,6 +15,12 @@ class APIClient:
     async def fetch_data(self, endpoint):
-        response = await self.session.get(endpoint)
-        return response.json()
+        for attempt in range(5):
+            response = await self.session.get(endpoint)
+            if response.status == 200:
+                return response.json()
+            await asyncio.sleep(1)
+        raise Exception('Max retries exceeded')

diff --git a/src/config.py b/src/config.py
index 7890abc..def1234 100644
--- a/src/config.py
+++ b/src/config.py
@@ -8,3 +8,4 @@ API_BASE_URL = 'https://api.example.com'
 TIMEOUT = 30
+MAX_RETRIES = 5
```

### Example Output

```json
{
  "repo_url": "https://github.com/example/async-service",
  "context": "PR #42: Add retry logic to external API calls",
  "changed_files": [
    {
      "path": "src/api/client.py",
      "diff": "diff --git a/src/api/client.py b/src/api/client.py\nindex 1234567..abcdefg 100644\n--- a/src/api/client.py\n+++ b/src/api/client.py\n@@ -15,6 +15,12 @@ class APIClient:\n     async def fetch_data(self, endpoint):\n-        response = await self.session.get(endpoint)\n-        return response.json()\n+        for attempt in range(5):\n+            response = await self.session.get(endpoint)\n+            if response.status == 200:\n+                return response.json()\n+            await asyncio.sleep(1)\n+        raise Exception('Max retries exceeded')"
    },
    {
      "path": "src/config.py",
      "diff": "diff --git a/src/config.py b/src/config.py\nindex 7890abc..def1234 100644\n--- a/src/config.py\n+++ b/src/config.py\n@@ -8,3 +8,4 @@ API_BASE_URL = 'https://api.example.com'\n TIMEOUT = 30\n+MAX_RETRIES = 5"
    }
  ],
  "metadata": {
    "pr_number": 42,
    "pr_url": "https://github.com/example/async-service/pull/42",
    "fetch_timestamp": "2026-01-30T20:15:00.000Z",
    "total_files": 2
  }
}
```

### Usage Notes

In this example:

- The tool fetched the diff from `https://github.com/example/async-service/pull/42.diff`
- The tool extracted 2 changed files from the unified diff
- The tool structured the data for direct input to CodeChangeIngestor
- The tool included PR metadata for context and traceability
- The tool made no analysis or risk assessment (that's the agent's job)
- The output is ready to be passed to CodeChangeIngestor without modification

### Agent Orchestration Example

```
1. User: "Analyze https://github.com/example/async-service/pull/42"

2. Agent invokes GitHubDiffFetcher:
   Input: {"pr_url": "https://github.com/example/async-service/pull/42"}
   Output: {repo_url, context, changed_files, metadata}

3. Agent invokes CodeChangeIngestor:
   Input: {repo_url, context, changed_files} (from GitHubDiffFetcher output)
   Output: {repository, context, files, metadata} (normalized)

4. Agent analyzes normalized data:
   - Detects retry loop without overall timeout
   - Classifies severity: High (8/10)
   - Classifies confidence: High (9/10)
   - Generates risk report

5. Agent returns HangGuard Risk Report to user
```

---

## 9. Future Considerations (Out of Scope for Hackathon)

While not part of the current design, future iterations could consider:

### Enhanced Metadata Extraction

- Fetch PR title, description, and author from GitHub API
- Include PR status (open, merged, closed)
- Extract commit SHAs and timestamps
- Include PR labels and milestone information

### Multi-Platform Support

- GitLab merge request diff fetching
- Bitbucket pull request diff fetching
- Azure DevOps pull request diff fetching
- Generic git diff URL support

### Robustness Improvements

- Retry logic for transient network failures
- Timeout configuration for slow responses
- Validation of diff content integrity
- Handling of binary file changes
- Support for large PRs (>100 files)

### Performance Optimizations

- Caching layer for repeated PR fetches
- Parallel fetching for batch analysis
- Incremental diff fetching for updated PRs
- Compression of large diff content

### Private Repository Support

- GitHub Personal Access Token authentication
- GitHub App installation token support
- OAuth flow for user authorization
- Secure credential storage and rotation

### Advanced Features

- Diff comparison across PR updates
- Conflict detection and resolution
- Submodule change tracking
- Renamed file detection and tracking

### Integration Enhancements

- Webhook-based automatic fetching
- CI/CD pipeline integration
- Real-time PR monitoring
- Batch processing of multiple PRs

These enhancements are intentionally deferred to maintain hackathon scope and demo simplicity. The current design prioritizes frictionless public PR analysis over comprehensive feature coverage.
