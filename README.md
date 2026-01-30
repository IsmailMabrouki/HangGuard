# HangGuard

**Prevent production hangs before code is merged.**

HangGuard focuses on **predicting runtime execution stalls before code is merged**, not on code style, syntax, or security scanning.

---

## Problem Statement

Every developer has experienced it: a test suite that freezes mid-run, a CI pipeline that times out mysteriously, or worse—a production application that hangs under load. These issues often stem from subtle async programming errors that are nearly impossible to catch during code review:

- **Async deadlocks**: Missing `await` keywords that cause race conditions
- **Blocking calls**: Synchronous operations in async contexts that freeze execution
- **Resource contention**: Improper lock handling or concurrent access patterns
- **Configuration issues**: Timeout settings, connection pools, or retry logic that can cause hangs

Existing tools fall short:

- **Linters** catch syntax errors but miss semantic async issues
- **Static analysis** tools lack context about runtime behavior patterns
- **CI pipelines** only detect hangs after they occur, wasting time and resources
- **Code review** relies on human pattern recognition, which is inconsistent and error-prone

By the time these issues surface, they've already consumed developer time, delayed releases, or worse—reached production.

---

## Project Vision

HangGuard is an **agentic AI system** that analyzes code changes before they're merged, identifying potential runtime hang and deadlock risks that traditional tools miss.

**How it works:**

1. Analyzes pull request diffs or repository changes
2. Identifies async patterns, blocking calls, and configuration risks
3. Performs multi-step reasoning to assess hang probability
4. Generates a structured, human-readable risk report with actionable recommendations

The goal is to shift hang detection **left**—catching issues during code review rather than in CI or production.

### Success Criteria (Phase 0)

HangGuard is considered successful in Phase 0 if it can:

- Analyze a real pull request from a public repository
- Identify at least one realistic hang or async-risk scenario
- Explain _why_ the risk exists
- Produce a structured report that a developer could act on

### Agentic Workflow

```mermaid
graph LR
    A[PR URL Input] --> B[GitHubDiffFetcher]
    B --> C[CodeChangeIngestor]
    C --> D[Pattern Detection]
    D --> E[Risk Classification]
    E --> F[Code Snippet Extraction]
    F --> G[Report Generation]

    B -.-> H[IBM watsonx<br/>Orchestrate]
    C -.-> H
    D -.-> H
    E -.-> H
    F -.-> H
    G -.-> H

    style A fill:#e1f5ff
    style G fill:#d4edda
    style H fill:#fff3cd
```

**Three-Tool Pipeline:**

1. **GitHubDiffFetcher** — Retrieves PR diff from public GitHub (no auth)
2. **CodeChangeIngestor** — Normalizes diff data for analysis
3. **HangGuard Agent** — Detects patterns, scores risks, generates report

---

## Why Agentic AI (Not Just a Chatbot)

HangGuard is designed as an **agentic system**, not a simple chatbot or prompt wrapper. Here's why that matters:

**Multi-step reasoning workflow:**

1. **Diff retrieval**: GitHubDiffFetcher fetches PR diff from public GitHub
2. **Data normalization**: CodeChangeIngestor structures diff for analysis
3. **Pattern detection**: Identifies async/await usage, blocking calls, and resource management
4. **Risk classification**: Evaluates severity (1-10) and confidence (1-10) scores
5. **Code extraction**: Extracts problematic code snippets with inline annotations
6. **Explanation**: Describes execution flow and trigger conditions
7. **Report generation**: Produces actionable recommendations with example fixes

**Agentic characteristics:**

- **Autonomous decision-making**: Determines which files to analyze based on change impact
- **Contextual reasoning**: Considers project-specific patterns and conventions
- **Iterative refinement**: Can re-analyze based on additional context or user feedback
- **Goal-oriented behavior**: Focuses on the objective (prevent hangs) rather than just answering questions

This is fundamentally different from a chatbot that responds to prompts. HangGuard **acts** on code with a clear goal and multi-step process.

---

## Hackathon Constraints & Alignment

**IBM Dev Day "AI Demystified" Hackathon**

This project is a **proof-of-concept** built to demonstrate agentic AI capabilities, not a production-ready tool.

**Core technology:**

- **IBM watsonx Orchestrate** serves as the orchestration platform for the agentic workflow

**Constraints:**

- ✅ Public repositories only (no private or proprietary code)
- ✅ Synthetic or publicly available test data
- ✅ No production deployment or real-world CI integration
- ✅ No authentication or user data handling

**Theme alignment: "AI Demystified — From idea to deployment"**

- Demonstrates practical agentic AI beyond simple chatbots
- Shows how AI can solve real developer problems
- Illustrates the journey from concept to working prototype

---

## Phase 0 Scope Definition

**IN SCOPE:**

- ✅ Frictionless PR diff retrieval from public GitHub (GitHubDiffFetcher)
- ✅ Pull request diff parsing and normalization (CodeChangeIngestor)
- ✅ Async/await pattern detection
- ✅ Configuration risk identification (timeouts, retries, connection pools)
- ✅ Severity (1-10) and confidence (1-10) scoring system
- ✅ Code snippet extraction with inline annotations
- ✅ Human-readable report generation with execution flow analysis

**OUT OF SCOPE:**

- ❌ Runtime execution or dynamic analysis
- ❌ CI/CD pipeline integration
- ❌ Authentication or authorization
- ❌ Private repository access
- ❌ Production deployment
- ❌ Real-time monitoring or alerting

---

## Phase 0 Checklist (Completed)

- [x] Scope locked and documented
- [x] Data compliance confirmed (public data only)
- [x] Agentic approach defined (multi-step reasoning workflow)
- [x] IBM watsonx Orchestrate identified as core platform
- [x] Proof-of-concept boundaries agreed (no production deployment)

## Phase 1 Status (Current)

- [x] Architecture design completed
- [x] watsonx Orchestrate workflow configured
- [x] Async pattern detection logic implemented
- [x] Risk classification model defined with severity + confidence scoring
- [x] Report generation template created with code snippet extraction
- [x] End-to-end demo prepared

### Phase 1 Enhancements

**✅ Severity + Confidence Scoring System**

- Numeric scoring (1-10) for both severity and confidence
- Clear guidelines for risk classification
- Enables prioritization of critical issues
- Provides transparency in agent reasoning

**✅ Code Snippet Extraction**

- Automatic extraction of problematic code sections
- Inline annotations highlighting specific issues
- Preserves context and formatting
- Includes line number references for easy navigation

---

## Future Work (Out of Scope for Hackathon)

The following enhancements are planned for future iterations but intentionally deferred to maintain hackathon scope:

### Multi-Language Support

- JavaScript/TypeScript async/await patterns
- Go goroutine and channel deadlock detection
- Rust async runtime hang detection
- Java CompletableFuture and thread pool analysis

### Advanced Analysis Features

- Historical pattern database for common hang scenarios
- Machine learning-based pattern recognition
- Cross-file dependency analysis
- Performance impact estimation

### Integration & Deployment

- GitHub Actions integration for automated PR analysis
- GitLab CI/CD pipeline support
- Slack/Teams notifications for high-severity findings
- REST API for programmatic access

### User Experience

- Interactive web UI for report visualization
- Code diff highlighting in reports
- Batch analysis for multiple PRs
- Customizable severity thresholds

### Enterprise Features

- Private repository support with secure authentication
- Team-specific pattern customization
- Analytics dashboard with metrics tracking
- Audit logging and compliance reporting

### Performance & Scalability

- Caching layer for repeated analyses
- Parallel processing for large codebases
- Incremental analysis for large diffs
- Rate limiting and quota management

---

## Next Steps

This README defines **Phase 0** of HangGuard. The next phase will focus on:

1. Designing the agentic workflow architecture
2. Configuring IBM watsonx Orchestrate
3. Implementing pattern detection logic
4. Building the risk classification system
5. Creating the demo for hackathon judges

---

**Built for IBM Dev Day "AI Demystified" Hackathon**
