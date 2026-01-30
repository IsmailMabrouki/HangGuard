# HangGuard — Tool Schema Definition

## 1. Tool Name

**CodeChangeIngestor**

---

## 2. Tool Purpose

The CodeChangeIngestor tool serves as the primary data ingestion mechanism for the HangGuard agent, enabling it to receive and process repository code changes for hang-risk analysis.

**What it does:**

- Accepts structured input containing repository context and code changes
- Normalizes file paths and diff content for consistent analysis
- Extracts relevant code context from pull request–style diffs
- Provides the agent with clean, structured data for pattern detection

**Why it exists:**

- Decouples data ingestion from agent reasoning logic
- Enables analysis of **public repositories and pull request diffs** without authentication
- Provides a standardized interface for code change input
- Supports the agentic workflow by delivering deterministic, analyzable data

**Design philosophy:**

- Avoids GitHub API authentication, webhooks, or CI/CD integration
- Operates on public data only (no tokens, secrets, or private repo access)
- Designed for hackathon proof-of-concept scope, not production deployment
- Enables frictionless demo scenarios with copy-paste simplicity

---

## 3. Design Principles

- **Frictionless Usage** — No authentication, API keys, or complex setup required
- **Public Data Only** — Operates exclusively on publicly accessible repository information
- **Read-Only Analysis** — Never modifies code, creates comments, or writes to repositories
- **Deterministic Inputs** — Same input always produces same normalized output
- **Hackathon-Proof-of-Concept Scope** — Optimized for demo clarity, not production scale
- **Zero External Dependencies** — No GitHub Apps, webhooks, or CI integration
- **Transparent Data Flow** — Clear input-to-output transformation with no hidden logic

---

## 4. Input Schema (STRICT)

The tool accepts a JSON object with the following structure:

```json
{
  "repo_url": "string (required)",
  "context": "string (optional)",
  "changed_files": [
    {
      "path": "string (required)",
      "diff": "string (required)"
    }
  ]
}
```

### Field Definitions

**`repo_url`** (required)

- Type: `string`
- Description: Public GitHub repository URL
- Format: `https://github.com/{owner}/{repo}`
- Example: `"https://github.com/example/project"`
- Constraints: Must be a valid public GitHub URL

**`context`** (optional)

- Type: `string`
- Description: Brief description of the change context (e.g., PR title, branch name)
- Max length: 500 characters
- Example: `"Add async retry logic to API client"`

**`changed_files`** (required)

- Type: `array`
- Description: List of files modified in this change
- Min items: 1
- Max items: 50 (hackathon scope limit)

**`changed_files[].path`** (required)

- Type: `string`
- Description: Relative file path from repository root
- Format: Unix-style path separators
- Example: `"src/api/client.py"`

**`changed_files[].diff`** (required)

- Type: `string`
- Description: Unified diff format showing changes
- Format: Standard git diff output (with `+` and `-` line prefixes)
- Must include sufficient context lines for analysis

### Validation Rules

- Repository URL must be publicly accessible
- At least one changed file must be provided
- Diff content must be non-empty
- File paths must not contain `..` or absolute paths
- Total payload size should not exceed 1MB (practical limit)

---

## 5. Output Schema (STRICT)

The tool returns a JSON object with normalized, analysis-ready data:

```json
{
  "repository": {
    "url": "string",
    "owner": "string",
    "name": "string"
  },
  "context": "string or null",
  "files": [
    {
      "path": "string",
      "language": "string or null",
      "changes": {
        "additions": "number",
        "deletions": "number",
        "total": "number"
      },
      "diff_content": "string",
      "extracted_context": {
        "added_lines": ["string"],
        "removed_lines": ["string"],
        "modified_functions": ["string"]
      }
    }
  ],
  "metadata": {
    "total_files": "number",
    "total_changes": "number",
    "ingestion_timestamp": "string (ISO 8601)"
  }
}
```

### Field Definitions

**`repository`**

- Parsed repository information from the input URL
- `owner`: Repository owner/organization name
- `name`: Repository name
- `url`: Original repository URL

**`context`**

- Pass-through of optional context string, or `null` if not provided

**`files`**

- Array of normalized file change objects
- Sorted by path for deterministic ordering

**`files[].path`**

- Normalized file path (forward slashes, no leading slash)

**`files[].language`**

- Detected programming language based on file extension
- `null` if language cannot be determined
- Examples: `"python"`, `"javascript"`, `"go"`, `"java"`

**`files[].changes`**

- Line change statistics extracted from diff
- `additions`: Number of lines added (`+` prefix)
- `deletions`: Number of lines removed (`-` prefix)
- `total`: Sum of additions and deletions

**`files[].diff_content`**

- Original diff content, preserved for agent analysis

**`files[].extracted_context`**

- Parsed code context for easier pattern detection
- `added_lines`: Array of added code lines (without `+` prefix)
- `removed_lines`: Array of removed code lines (without `-` prefix)
- `modified_functions`: Array of function/method names detected in changes

**`metadata`**

- Summary statistics and processing information
- `total_files`: Count of files in the change set
- `total_changes`: Sum of all line changes across files
- `ingestion_timestamp`: ISO 8601 timestamp of when tool processed the input

### Output Guarantees

- No inferred risks or analysis conclusions (agent's responsibility)
- Deterministic output for identical input
- All file paths normalized to Unix-style format
- Language detection is best-effort (may be `null`)
- Extracted context is informational, not exhaustive

---

## 6. Agent Interaction Flow

The CodeChangeIngestor tool integrates with the HangGuard agent workflow as follows:

### Step-by-Step Flow

**1. Agent Invocation**

- The agent receives a task to analyze code changes
- Agent constructs a tool invocation with repository URL and changed files
- Agent calls CodeChangeIngestor with structured JSON input

**2. Tool Processing**

- Tool validates input schema
- Parses repository URL to extract owner and name
- Normalizes file paths and diff content
- Extracts line-level changes and code context
- Detects programming languages from file extensions
- Computes change statistics

**3. Tool Response**

- Tool returns normalized JSON output
- Output contains no analysis or risk assessment
- Data is structured for pattern detection

**4. Agent Analysis (Phase 1 Workflow)**

- **Step 1 (Input Understanding):** Agent confirms repository and changed files from tool output
- **Step 2 (Change Impact Assessment):** Agent uses `files[].path` and `files[].language` to prioritize analysis
- **Step 3 (Pattern Detection):** Agent analyzes `extracted_context.added_lines` and `diff_content` for hang-risk patterns
- **Step 4 (Risk Classification):** Agent classifies detected patterns by severity
- **Step 5 (Explanation & Reasoning):** Agent references specific `files[].path` and code snippets
- **Step 6 (Recommendation Generation):** Agent suggests mitigations based on detected patterns
- **Step 7 (Report Generation):** Agent produces final HangGuard Risk Report

### Data Flow Diagram

```
User Input (PR diff)
    ↓
CodeChangeIngestor Tool
    ↓
Normalized JSON Output
    ↓
HangGuard Agent (Phase 1 Workflow)
    ↓
Risk Report
```

### Key Integration Points

- Tool output `files[].language` helps agent prioritize async-heavy languages (Python, JavaScript, Go)
- Tool output `extracted_context.added_lines` enables focused pattern matching
- Tool output `files[].path` provides file references for risk report
- Tool output `metadata.total_changes` helps agent assess change scope

---

## 7. Constraints & Non-Goals

### What the Tool Does NOT Do

- **No Code Execution:** Tool never runs, compiles, or interprets code
- **No Runtime Analysis:** Tool does not collect metrics, logs, or performance data
- **No Private Repository Access:** Tool only processes public repository data
- **No Authentication:** Tool does not use GitHub tokens, API keys, or OAuth
- **No Risk Analysis:** Tool does not detect patterns or classify risks (agent's job)
- **No Code Modification:** Tool is strictly read-only
- **No External API Calls:** Tool does not fetch data from GitHub or other services
- **No CI/CD Integration:** Tool does not hook into build pipelines or deployment systems
- **No Comment Generation:** Tool does not post comments to pull requests
- **No Persistent Storage:** Tool does not store or cache repository data

### Intentionally Avoided Problems

- **GitHub API Rate Limits:** By not using the API, tool avoids authentication and rate limiting
- **Webhook Complexity:** No need for server infrastructure or event handling
- **Security Concerns:** No secrets, tokens, or credentials to manage
- **Scalability Challenges:** Designed for demo scope, not production traffic
- **Multi-Repository Orchestration:** Single repository per invocation keeps it simple

### Scope Boundaries

- **Hackathon-Appropriate:** Optimized for demo clarity and judge comprehension
- **Proof-of-Concept:** Not intended for production deployment without significant hardening
- **Public Data Only:** Assumes all analyzed code is publicly accessible
- **Manual Input:** Expects human-curated diffs, not automated CI triggers

---

## 8. Example Usage (Illustrative)

### Example Input

```json
{
  "repo_url": "https://github.com/example/async-service",
  "context": "Add retry logic to external API calls",
  "changed_files": [
    {
      "path": "src/api/client.py",
      "diff": "@@ -15,6 +15,12 @@ class APIClient:\n     async def fetch_data(self, endpoint):\n-        response = await self.session.get(endpoint)\n-        return response.json()\n+        for attempt in range(5):\n+            response = await self.session.get(endpoint)\n+            if response.status == 200:\n+                return response.json()\n+            await asyncio.sleep(1)\n+        raise Exception('Max retries exceeded')"
    },
    {
      "path": "src/config.py",
      "diff": "@@ -8,3 +8,4 @@ API_BASE_URL = 'https://api.example.com'\n TIMEOUT = 30\n+MAX_RETRIES = 5"
    }
  ]
}
```

### Example Output

```json
{
  "repository": {
    "url": "https://github.com/example/async-service",
    "owner": "example",
    "name": "async-service"
  },
  "context": "Add retry logic to external API calls",
  "files": [
    {
      "path": "src/api/client.py",
      "language": "python",
      "changes": {
        "additions": 6,
        "deletions": 2,
        "total": 8
      },
      "diff_content": "@@ -15,6 +15,12 @@ class APIClient:\n     async def fetch_data(self, endpoint):\n-        response = await self.session.get(endpoint)\n-        return response.json()\n+        for attempt in range(5):\n+            response = await self.session.get(endpoint)\n+            if response.status == 200:\n+                return response.json()\n+            await asyncio.sleep(1)\n+        raise Exception('Max retries exceeded')",
      "extracted_context": {
        "added_lines": [
          "        for attempt in range(5):",
          "            response = await self.session.get(endpoint)",
          "            if response.status == 200:",
          "                return response.json()",
          "            await asyncio.sleep(1)",
          "        raise Exception('Max retries exceeded')"
        ],
        "removed_lines": [
          "        response = await self.session.get(endpoint)",
          "        return response.json()"
        ],
        "modified_functions": ["fetch_data"]
      }
    },
    {
      "path": "src/config.py",
      "language": "python",
      "changes": {
        "additions": 1,
        "deletions": 0,
        "total": 1
      },
      "diff_content": "@@ -8,3 +8,4 @@ API_BASE_URL = 'https://api.example.com'\n TIMEOUT = 30\n+MAX_RETRIES = 5",
      "extracted_context": {
        "added_lines": ["MAX_RETRIES = 5"],
        "removed_lines": [],
        "modified_functions": []
      }
    }
  ],
  "metadata": {
    "total_files": 2,
    "total_changes": 9,
    "ingestion_timestamp": "2026-01-30T18:27:00.000Z"
  }
}
```

### Analysis Notes

In this example:

- The agent would receive normalized data about two Python files
- The `extracted_context.added_lines` in `client.py` shows a retry loop pattern
- The agent would detect potential hang risk: infinite retry without timeout
- The agent would reference `src/api/client.py` in its risk report
- The agent would note that `MAX_RETRIES` is defined but `TIMEOUT` is not used in the retry logic
- The tool itself makes no such analysis — it only provides structured data

---

## Appendix: Future Considerations (Out of Scope for Hackathon)

While not part of the current design, future iterations could consider:

- Support for GitLab, Bitbucket, or other platforms
- Batch processing of multiple pull requests
- Integration with GitHub API for automated PR monitoring
- Caching layer for repeated analysis of same commits
- Support for private repositories with secure token management
- Webhook-based real-time analysis triggers
- Enhanced language detection with AST parsing
- Diff validation and syntax checking

These enhancements are intentionally deferred to maintain hackathon scope and demo simplicity.
